from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from auth import get_current_user
from pydantic import BaseModel
from datetime import datetime
import models
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

router = APIRouter()

def dev_only(user=Depends(get_current_user)):
    if user.role != "developer":
        raise HTTPException(status_code=403, detail="Developer only")
    return user

class FeeIn(BaseModel):
    platform_fee: float

class SettleIn(BaseModel):
    payment_ids: list[int]

def get_platform_fee(db: Session) -> float:
    setting = db.query(models.PlatformSettings).filter_by(key="platform_fee").first()
    if not setting:
        setting = models.PlatformSettings(key="platform_fee", value="5.0")
        db.add(setting)
        db.commit()
    return float(setting.value)

@router.get("/stats")
def dev_stats(db: Session = Depends(get_db), _=Depends(dev_only)):
    users = db.query(models.User).all()
    courses = db.query(models.Course).all()
    enrollments = db.query(models.Enrollment).all()
    payments = db.query(models.Payment).filter(models.Payment.status == "paid").all()
    certificates = db.query(models.Certificate).all()
    platform_fee = get_platform_fee(db)
    total_revenue = sum(p.amount for p in payments)
    platform_earnings = sum(p.platform_fee for p in payments)
    return {
        "total_users": len(users),
        "total_students": len([u for u in users if u.role == "student"]),
        "total_teachers": len([u for u in users if u.role == "teacher"]),
        "total_courses": len(courses),
        "total_enrollments": len(enrollments),
        "total_revenue": total_revenue,
        "platform_earnings": platform_earnings,
        "total_certificates": len(certificates),
        "platform_fee": platform_fee,
        "recent_users": [{
            "id": u.id, "name": u.name, "email": u.email,
            "role": u.role, "created_at": u.created_at
        } for u in sorted(users, key=lambda x: x.created_at, reverse=True)[:10]]
    }

@router.get("/users")
def all_users(db: Session = Depends(get_db), _=Depends(dev_only)):
    users = db.query(models.User).all()
    result = []
    for u in users:
        enrollments = db.query(models.Enrollment).filter(
            models.Enrollment.user_id == u.id
        ).count()
        payments = db.query(models.Payment).filter(
            models.Payment.user_id == u.id,
            models.Payment.status == "paid"
        ).all()
        result.append({
            "id": u.id,
            "name": u.name,
            "email": u.email,
            "role": u.role,
            "enrollments": enrollments,
            "total_spent": sum(p.amount for p in payments),
            "referral_code": u.referral_code,
            "created_at": u.created_at
        })
    return result


# ───────────────────────── delete user (safe cascade) ─────────────────────────

# Children first, so nothing is still pointing at rows we delete later.
# ":uid" is the id of the user being deleted.
_CLEANUP_STATEMENTS = [
    # --- subscriptions (as the institute AND as a student) ---
    "DELETE FROM subscription_payments WHERE user_id = :uid OR institute_id = :uid",
    "DELETE FROM subscription_enrollments WHERE user_id = :uid "
    "   OR plan_id IN (SELECT id FROM subscription_plans WHERE institute_id = :uid)",
    "DELETE FROM subscriptions WHERE user_id = :uid "
    "   OR plan_id IN (SELECT id FROM subscription_plans WHERE institute_id = :uid)",
    "DELETE FROM subscription_plans WHERE institute_id = :uid",

    # --- forum: replies to this user's posts first, then the user's own posts ---
    "DELETE FROM discussions WHERE parent_id IN (SELECT id FROM discussions WHERE user_id = :uid)",
    "DELETE FROM discussions WHERE user_id = :uid",

    # --- data that belongs to the user ---
    "DELETE FROM notifications WHERE user_id = :uid",
    "DELETE FROM ai_tutor_messages WHERE user_id = :uid",
    "DELETE FROM student_notes WHERE user_id = :uid",
    "DELETE FROM wishlists WHERE user_id = :uid",
    "DELETE FROM course_ratings WHERE user_id = :uid",
    "DELETE FROM study_streaks WHERE user_id = :uid",
    "DELETE FROM user_profiles WHERE user_id = :uid",
    "DELETE FROM video_watches WHERE user_id = :uid",
    "DELETE FROM quiz_attempts WHERE user_id = :uid",
    "DELETE FROM assignment_submissions WHERE user_id = :uid",
    "DELETE FROM assessments WHERE user_id = :uid",
    "DELETE FROM attendance WHERE user_id = :uid",
    "DELETE FROM certificates WHERE user_id = :uid",
    "DELETE FROM enrollments WHERE user_id = :uid",
    "DELETE FROM payments WHERE user_id = :uid",
    "DELETE FROM referrals WHERE referrer_id = :uid OR referred_id = :uid",  # no user_id column here
    "DELETE FROM teacher_profiles WHERE user_id = :uid",
    "DELETE FROM coupon_codes WHERE created_by = :uid",

    # --- things this user created/owned that OTHER people's data depends on:
    #     keep the rows, just detach them from the deleted user ---
    "UPDATE attendance SET marked_by = NULL WHERE marked_by = :uid",
    "UPDATE certificates SET issued_by = NULL WHERE issued_by = :uid",
    "UPDATE users SET referred_by = NULL WHERE referred_by = :uid",
    "UPDATE courses SET instructor_id = NULL WHERE instructor_id = :uid",
    "UPDATE assignments SET created_by = NULL WHERE created_by = :uid",
    "UPDATE quizzes SET created_by = NULL WHERE created_by = :uid",
    "UPDATE announcements SET created_by = NULL WHERE created_by = :uid",
    "UPDATE live_classes SET created_by = NULL WHERE created_by = :uid",
]

# Finds EVERY column in the database that has a foreign key to users.id,
# so tables added later (e.g. via AI Studio) are cleaned up automatically.
_FK_LOOKUP_SQL = """
SELECT kcu.table_name, kcu.column_name, col.is_nullable
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
  ON kcu.constraint_name = tc.constraint_name AND kcu.table_schema = tc.table_schema
JOIN information_schema.constraint_column_usage ccu
  ON ccu.constraint_name = tc.constraint_name AND ccu.table_schema = tc.table_schema
JOIN information_schema.columns col
  ON col.table_schema = kcu.table_schema
 AND col.table_name = kcu.table_name
 AND col.column_name = kcu.column_name
WHERE tc.constraint_type = 'FOREIGN KEY'
  AND ccu.table_name = 'users' AND ccu.column_name = 'id'
  AND tc.table_schema = 'public'
"""

# Columns that mean "this row belongs to the user" -> delete the row
_OWNER_COLUMNS = {"user_id", "student_id", "owner_id", "referrer_id", "referred_id", "institute_id"}


def _cleanup(db: Session, sql: str, uid: int):
    """Run ONE cleanup statement inside its own SAVEPOINT.
    In PostgreSQL a single failed statement aborts the whole transaction.
    A savepoint isolates the failure, so a missing table/column only skips
    that one statement (and logs it) instead of breaking everything after it."""
    try:
        with db.begin_nested():
            db.execute(text(sql), {"uid": uid})
    except Exception as e:
        first_line = str(e).splitlines()[0] if str(e) else ""
        print(f"[delete_user] skipped: {sql[:70]} -> {type(e).__name__}: {first_line}")


def _sweep_unknown_references(db: Session, uid: int):
    """Safety net: clean any other table that still references this user."""
    try:
        with db.begin_nested():
            rows = db.execute(text(_FK_LOOKUP_SQL)).fetchall()
    except Exception as e:
        print(f"[delete_user] FK lookup failed: {e}")
        return

    for table, column, nullable in rows:
        if table == "users":  # never touch other users' rows
            continue
        # identifiers come from the DB catalog; quote them anyway
        t = '"' + table.replace('"', '""') + '"'
        c = '"' + column.replace('"', '""') + '"'
        if column in _OWNER_COLUMNS or nullable == "NO":
            _cleanup(db, f"DELETE FROM {t} WHERE {c} = :uid", uid)
        else:
            _cleanup(db, f"UPDATE {t} SET {c} = NULL WHERE {c} = :uid", uid)


@router.delete("/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db), user=Depends(dev_only)):
    """Delete a user and everything that references them, atomically."""
    if user.id == user_id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")

    target = db.query(models.User).filter(models.User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    name = target.name

    # 1) known tables, in a safe order
    for sql in _CLEANUP_STATEMENTS:
        _cleanup(db, sql, user_id)

    # 2) anything else that still points at this user
    _sweep_unknown_references(db, user_id)

    # 3) finally remove the user. If this still fails, EVERYTHING above is
    #    rolled back, so a user is never left half-deleted.
    try:
        db.execute(text("DELETE FROM users WHERE id = :uid"), {"uid": user_id})
        db.commit()
    except IntegrityError as e:
        db.rollback()
        reason = " ".join(line.strip() for line in str(e.orig).splitlines()[:2])
        raise HTTPException(status_code=409, detail=f"Could not delete user: {reason}")

    return {"message": f"User {name} deleted successfully"}

@router.patch("/users/{user_id}/role")
def change_role(user_id: int, role: str, db: Session = Depends(get_db), _=Depends(dev_only)):
    if role not in ["student", "teacher", "developer"]:
        raise HTTPException(status_code=400, detail="Invalid role")
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.role = role
    db.commit()
    return {"message": f"Role updated to {role}"}

@router.get("/platform-fee")
def get_fee(db: Session = Depends(get_db), _=Depends(dev_only)):
    return {"platform_fee": get_platform_fee(db)}

@router.patch("/platform-fee")
def update_fee(data: FeeIn, db: Session = Depends(get_db), _=Depends(dev_only)):
    if data.platform_fee < 0:
        raise HTTPException(status_code=400, detail="Fee cannot be negative")
    setting = db.query(models.PlatformSettings).filter_by(key="platform_fee").first()
    if not setting:
        setting = models.PlatformSettings(key="platform_fee", value=str(data.platform_fee))
        db.add(setting)
    else:
        setting.value = str(data.platform_fee)
        setting.updated_at = datetime.utcnow()
    db.commit()
    return {"platform_fee": data.platform_fee, "message": "Platform fee updated"}

@router.get("/settlements")
def all_settlements(db: Session = Depends(get_db), _=Depends(dev_only)):
    payments = db.query(models.Payment).filter(models.Payment.status == "paid").all()
    result = []
    for p in payments:
        course = db.query(models.Course).filter(models.Course.id == p.course_id).first()
        student = db.query(models.User).filter(models.User.id == p.user_id).first()
        teacher = None
        if course and course.instructor_id:
            teacher = db.query(models.User).filter(models.User.id == course.instructor_id).first()
        teacher_profile = None
        if course and course.instructor_id:
            teacher_profile = db.query(models.TeacherProfile).filter_by(
                user_id=course.instructor_id
            ).first()
        result.append({
            "payment_id": p.id,
            "course": course.title if course else "",
            "student": student.name if student else "",
            "teacher": teacher.name if teacher else "",
            "teacher_upi": teacher_profile.upi_id if teacher_profile else None,
            "teacher_account": teacher_profile.bank_account_number if teacher_profile else None,
            "teacher_ifsc": teacher_profile.bank_ifsc if teacher_profile else None,
            "total_amount": p.amount,
            "platform_fee": p.platform_fee,
            "teacher_amount": p.teacher_amount,
            "teacher_paid": p.teacher_paid,
            "date": p.created_at
        })
    return result

@router.patch("/settlements/{payment_id}/mark-settled")
def mark_settled(payment_id: int, db: Session = Depends(get_db), _=Depends(dev_only)):
    payment = db.query(models.Payment).filter(models.Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    payment.teacher_paid = True
    if payment.course and payment.course.instructor_id:
        profile = db.query(models.TeacherProfile).filter_by(
            user_id=payment.course.instructor_id
        ).first()
        if profile:
            profile.payout_total += payment.teacher_amount
            if profile.payout_pending >= payment.teacher_amount:
                profile.payout_pending -= payment.teacher_amount
    db.commit()
    return {"message": "Marked as settled"}

@router.get("/platform-earnings")
def platform_earnings(db: Session = Depends(get_db), _=Depends(dev_only)):
    payments = db.query(models.Payment).filter(models.Payment.status == "paid").all()
    total = sum(p.platform_fee for p in payments)
    monthly = {}
    for p in payments:
        key = p.created_at.strftime("%b %Y")
        monthly[key] = monthly.get(key, 0) + p.platform_fee
    return {
        "total_platform_earnings": total,
        "monthly": monthly,
        "transactions": len(payments)
    }