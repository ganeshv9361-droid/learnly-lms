"""
routes/subscriptions.py
Monthly subscription plans for coaching institutes.

Flow:
  Institute (teacher) creates a plan  ->  student pays via Razorpay
  -> backend verifies payment -> student is enrolled in ALL institute courses
  -> on expiry the subscription-granted enrollments are removed
     (progress is saved and restored on renewal).
"""
import os
import time
from datetime import datetime, timezone, timedelta
from typing import Optional

import razorpay
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

import models
from auth import get_current_user
from database import get_db
from routes.notifications import create_notification

router = APIRouter()


# ───────────────────────── helpers ─────────────────────────

def _now():
    return datetime.now(timezone.utc)


def _aware(dt):
    """Make sure a datetime is timezone-aware before comparing."""
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _razorpay():
    """Create a Razorpay client from env vars (already set on Render)."""
    key_id = os.getenv("RAZORPAY_KEY_ID")
    secret = os.getenv("RAZORPAY_KEY_SECRET")
    if not key_id or not secret:
        raise HTTPException(status_code=500, detail="Payments are not configured on the server")
    return razorpay.Client(auth=(key_id, secret)), key_id


def _platform_fee(db: Session) -> float:
    """Flat platform fee per payment. Uses the 'platform_fee' setting, default Rs 5."""
    row = db.query(models.PlatformSettings).filter_by(key="platform_fee").first()
    try:
        return float(row.value) if row else 5.0
    except (TypeError, ValueError):
        return 5.0


def _institute_courses(db: Session, institute_id: int):
    return db.query(models.Course).filter(models.Course.instructor_id == institute_id).all()


def _grant_access(db: Session, user_id: int, plan: models.SubscriptionPlan):
    """Enroll the student in every course of the institute (skips ones already enrolled)."""
    for course in _institute_courses(db, plan.institute_id):
        enrolled = db.query(models.Enrollment).filter_by(user_id=user_id, course_id=course.id).first()
        if enrolled:
            continue  # already has access (free enroll or purchase) - leave untouched

        link = db.query(models.SubscriptionEnrollment).filter_by(
            user_id=user_id, course_id=course.id).first()
        restored = (link.saved_progress or 0.0) if link else 0.0

        db.add(models.Enrollment(user_id=user_id, course_id=course.id, progress=restored))
        if link:
            link.active = True
            link.plan_id = plan.id
        else:
            db.add(models.SubscriptionEnrollment(
                user_id=user_id, course_id=course.id, plan_id=plan.id,
                saved_progress=0.0, active=True))


def _revoke_access(db: Session, user_id: int, plan_id: int):
    """Remove ONLY the enrollments this subscription created; remember progress."""
    links = db.query(models.SubscriptionEnrollment).filter_by(
        user_id=user_id, plan_id=plan_id, active=True).all()
    for link in links:
        enrollment = db.query(models.Enrollment).filter_by(
            user_id=user_id, course_id=link.course_id).first()
        if enrollment:
            link.saved_progress = enrollment.progress or 0.0
            db.delete(enrollment)
        link.active = False


def _refresh_user(db: Session, user_id: int):
    """Lazy maintenance, run whenever the student opens the app:
       - expire lapsed subscriptions and remove access
       - unlock courses the institute added after the student subscribed
       - send a reminder 3 days before expiry"""
    now = _now()
    subs = db.query(models.Subscription).filter_by(user_id=user_id, status="active").all()
    for sub in subs:
        plan = db.query(models.SubscriptionPlan).filter_by(id=sub.plan_id).first()
        if not plan:
            continue
        expires = _aware(sub.expires_at)

        if expires <= now:
            sub.status = "expired"
            _revoke_access(db, user_id, sub.plan_id)
            db.commit()
            create_notification(
                db, user_id, "Subscription expired",
                f"Your {plan.name} plan has ended. Renew to get your courses back - your progress is saved.",
                "subscription")
            continue

        _grant_access(db, user_id, plan)

        if (expires - now).days <= 3 and not sub.reminded:
            sub.reminded = True
            db.commit()
            create_notification(
                db, user_id, "Plan expiring soon",
                f"Your {plan.name} plan ends on {expires.strftime('%d %b %Y')}. Renew to keep access.",
                "subscription")
    db.commit()


# ───────────────────────── schemas ─────────────────────────

class PlanIn(BaseModel):
    name: str
    description: Optional[str] = ""
    price_monthly: float


class CheckoutIn(BaseModel):
    plan_id: int


class VerifyIn(BaseModel):
    plan_id: int
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


# ───────────────────── institute (teacher) endpoints ─────────────────────

@router.post("/plans")
def create_plan(data: PlanIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    """Institute creates a monthly plan that covers all of its courses."""
    if user.role not in ("teacher", "developer"):
        raise HTTPException(status_code=403, detail="Only institutes (teachers) can create plans")
    if not data.name.strip():
        raise HTTPException(status_code=400, detail="Plan name is required")
    if data.price_monthly < 1:
        raise HTTPException(status_code=400, detail="Price must be at least Rs 1")

    plan = models.SubscriptionPlan(
        institute_id=user.id,
        name=data.name.strip(),
        description=(data.description or "").strip(),
        price_monthly=round(data.price_monthly, 2),
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return {"id": plan.id, "message": "Plan created"}


@router.get("/plans/mine")
def my_plans(db: Session = Depends(get_db), user=Depends(get_current_user)):
    """Plans owned by this institute, with subscriber and course counts."""
    if user.role not in ("teacher", "developer"):
        raise HTTPException(status_code=403, detail="Institutes only")
    course_count = len(_institute_courses(db, user.id))
    result = []
    for p in db.query(models.SubscriptionPlan).filter_by(institute_id=user.id).all():
        active = db.query(models.Subscription).filter_by(plan_id=p.id, status="active").count()
        result.append({
            "id": p.id, "name": p.name, "description": p.description,
            "price_monthly": p.price_monthly, "is_active": p.is_active,
            "active_subscribers": active, "course_count": course_count,
        })
    return result


@router.patch("/plans/{plan_id}/toggle")
def toggle_plan(plan_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    """Pause or resume selling a plan. Existing subscribers keep access."""
    plan = db.query(models.SubscriptionPlan).filter_by(id=plan_id, institute_id=user.id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    plan.is_active = not plan.is_active
    db.commit()
    return {"is_active": plan.is_active}


@router.get("/institute/subscribers")
def institute_subscribers(db: Session = Depends(get_db), user=Depends(get_current_user)):
    """Subscriber list and earnings summary for the institute dashboard."""
    if user.role not in ("teacher", "developer"):
        raise HTTPException(status_code=403, detail="Institutes only")

    plans = db.query(models.SubscriptionPlan).filter_by(institute_id=user.id).all()
    plan_names = {p.id: p.name for p in plans}

    subs = []
    if plan_names:
        subs = (db.query(models.Subscription)
                .filter(models.Subscription.plan_id.in_(list(plan_names.keys())))
                .order_by(models.Subscription.started_at.desc()).all())

    subscribers = []
    for s in subs:
        student = db.query(models.User).filter_by(id=s.user_id).first()
        subscribers.append({
            "name": student.name if student else "Student",
            "email": student.email if student else "",
            "plan": plan_names.get(s.plan_id, ""),
            "status": s.status,
            "expires_at": s.expires_at,
        })

    payments = db.query(models.SubscriptionPayment).filter_by(institute_id=user.id).all()
    return {
        "active_subscribers": sum(1 for s in subs if s.status == "active"),
        "total_gross": round(sum(p.amount for p in payments), 2),
        "total_fee": round(sum(p.platform_fee for p in payments), 2),
        "total_net": round(sum(p.institute_amount for p in payments), 2),
        "subscribers": subscribers,
    }


# ───────────────────────── student endpoints ─────────────────────────

@router.get("/plans/browse")
def browse_plans(db: Session = Depends(get_db), user=Depends(get_current_user)):
    """All plans currently on sale, flagged if the student is already subscribed."""
    result = []
    for p in db.query(models.SubscriptionPlan).filter_by(is_active=True).all():
        institute = db.query(models.User).filter_by(id=p.institute_id).first()
        subscribed = db.query(models.Subscription).filter_by(
            user_id=user.id, plan_id=p.id, status="active").first() is not None
        result.append({
            "id": p.id, "name": p.name, "description": p.description,
            "price_monthly": p.price_monthly, "duration_days": p.duration_days,
            "institute_name": institute.name if institute else "Institute",
            "course_count": len(_institute_courses(db, p.institute_id)),
            "subscribed": subscribed,
        })
    return result


@router.post("/checkout")
def checkout(data: CheckoutIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    """Create a Razorpay order for a plan (works for first purchase and renewal)."""
    plan = db.query(models.SubscriptionPlan).filter_by(id=data.plan_id, is_active=True).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not available")

    client, key_id = _razorpay()
    amount_paise = int(round(plan.price_monthly * 100))
    try:
        order = client.order.create({
            "amount": amount_paise,
            "currency": "INR",
            "receipt": f"sub_{user.id}_{plan.id}_{int(time.time())}"[:40],
            # notes let us confirm at verify time that this order belongs to this plan + user
            "notes": {"type": "subscription", "plan_id": str(plan.id), "user_id": str(user.id)},
        })
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Could not create payment order: {e}")

    return {
        "order_id": order["id"], "amount": amount_paise, "currency": "INR",
        "key_id": key_id, "plan_name": plan.name,
    }


@router.post("/verify")
def verify(data: VerifyIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    """Verify the payment, then activate or extend the subscription."""
    plan = db.query(models.SubscriptionPlan).filter_by(id=data.plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    client, _ = _razorpay()

    # 1) The signature proves Razorpay really processed this payment
    try:
        client.utility.verify_payment_signature({
            "razorpay_order_id": data.razorpay_order_id,
            "razorpay_payment_id": data.razorpay_payment_id,
            "razorpay_signature": data.razorpay_signature,
        })
    except razorpay.errors.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Payment verification failed")

    # 2) Replay guard - one payment can only be used once
    if db.query(models.SubscriptionPayment).filter_by(
            razorpay_payment_id=data.razorpay_payment_id).first():
        raise HTTPException(status_code=400, detail="This payment was already processed")

    # 3) The order must be for THIS plan, THIS user and THIS price
    try:
        order = client.order.fetch(data.razorpay_order_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Could not confirm the payment order")
    notes = order.get("notes") or {}
    if (str(notes.get("plan_id")) != str(plan.id)
            or str(notes.get("user_id")) != str(user.id)
            or order.get("amount") != int(round(plan.price_monthly * 100))):
        raise HTTPException(status_code=400, detail="Payment does not match this plan")

    # 4) Create the subscription, or extend it if one is already active
    now = _now()
    sub = db.query(models.Subscription).filter_by(
        user_id=user.id, plan_id=plan.id, status="active").first()
    if sub:
        base = max(_aware(sub.expires_at), now)  # renewing early never wastes days
        sub.expires_at = base + timedelta(days=plan.duration_days)
        sub.reminded = False
    else:
        sub = models.Subscription(
            user_id=user.id, plan_id=plan.id, status="active",
            started_at=now, expires_at=now + timedelta(days=plan.duration_days))
        db.add(sub)
    db.flush()

    # 5) Record the payment split (platform fee vs institute earnings)
    fee = min(_platform_fee(db), plan.price_monthly)
    db.add(models.SubscriptionPayment(
        subscription_id=sub.id, user_id=user.id, plan_id=plan.id,
        institute_id=plan.institute_id, amount=plan.price_monthly,
        platform_fee=fee, institute_amount=round(plan.price_monthly - fee, 2),
        razorpay_order_id=data.razorpay_order_id,
        razorpay_payment_id=data.razorpay_payment_id))

    # 6) Unlock every course of the institute
    _grant_access(db, user.id, plan)
    db.commit()

    create_notification(
        db, user.id, "Subscription active",
        f"You now have access to all {plan.name} courses until {_aware(sub.expires_at).strftime('%d %b %Y')}.",
        "subscription")
    create_notification(
        db, plan.institute_id, "New subscriber",
        f"{user.name} subscribed to {plan.name}.", "subscription")

    return {"message": "Subscription active", "expires_at": sub.expires_at}


@router.get("/my")
def my_subscriptions(db: Session = Depends(get_db), user=Depends(get_current_user)):
    """The student's subscriptions. Also runs expiry / new-course unlock / reminders."""
    _refresh_user(db, user.id)
    now = _now()
    result = []
    subs = (db.query(models.Subscription).filter_by(user_id=user.id)
            .order_by(models.Subscription.started_at.desc()).all())
    for s in subs:
        plan = db.query(models.SubscriptionPlan).filter_by(id=s.plan_id).first()
        if not plan:
            continue
        institute = db.query(models.User).filter_by(id=plan.institute_id).first()
        expires = _aware(s.expires_at)
        result.append({
            "id": s.id, "plan_id": plan.id, "plan_name": plan.name,
            "institute_name": institute.name if institute else "Institute",
            "price_monthly": plan.price_monthly, "status": s.status,
            "expires_at": s.expires_at,
            "days_left": max((expires - now).days, 0) if s.status == "active" else 0,
            "course_count": len(_institute_courses(db, plan.institute_id)),
        })
    return result