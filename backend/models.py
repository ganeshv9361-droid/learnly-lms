from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from database import Base

def now():
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="student")
    referral_code = Column(String, unique=True, nullable=True)
    referred_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=now)
    enrollments = relationship("Enrollment", back_populates="user", foreign_keys="Enrollment.user_id")
    attendance = relationship("Attendance", back_populates="user", foreign_keys="Attendance.user_id")
    assessments = relationship("Assessment", back_populates="user")
    certificates = relationship("Certificate", back_populates="user", foreign_keys="Certificate.user_id")
    submissions = relationship("AssignmentSubmission", back_populates="user")
    quiz_attempts = relationship("QuizAttempt", back_populates="user")
    payments = relationship("Payment", back_populates="user")
    video_watches = relationship("VideoWatch", back_populates="user")
    teacher_profile = relationship("TeacherProfile", back_populates="user", uselist=False, foreign_keys="TeacherProfile.user_id")

class TeacherProfile(Base):
    __tablename__ = "teacher_profiles"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    phone = Column(String, nullable=True)
    whatsapp = Column(String, nullable=True)
    office_hours = Column(String, nullable=True)
    bio = Column(Text, nullable=True)
    bank_account_name = Column(String, nullable=True)
    bank_account_number = Column(String, nullable=True)
    bank_ifsc = Column(String, nullable=True)
    bank_name = Column(String, nullable=True)
    upi_id = Column(String, nullable=True)
    payout_pending = Column(Float, default=0.0)
    payout_total = Column(Float, default=0.0)
    updated_at = Column(DateTime(timezone=True), default=now)
    user = relationship("User", back_populates="teacher_profile", foreign_keys=[user_id])

class PlatformSettings(Base):
    __tablename__ = "platform_settings"
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String, unique=True, nullable=False)
    value = Column(String, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=now)

class Course(Base):
    __tablename__ = "courses"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text)
    instructor = Column(String)
    instructor_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    total_modules = Column(Integer, default=0)
    is_paid = Column(Boolean, default=False)
    price = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), default=now)
    enrollments = relationship("Enrollment", back_populates="course")
    attendance = relationship("Attendance", back_populates="course")
    assessments = relationship("Assessment", back_populates="course")
    certificates = relationship("Certificate", back_populates="course")
    videos = relationship("Video", back_populates="course")
    assignments = relationship("Assignment", back_populates="course")
    quizzes = relationship("Quiz", back_populates="course")
    announcements = relationship("Announcement", back_populates="course")
    payments = relationship("Payment", back_populates="course")
    category = Column(String, nullable=True, default="General")

class Enrollment(Base):
    __tablename__ = "enrollments"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    course_id = Column(Integer, ForeignKey("courses.id"))
    progress = Column(Float, default=0.0)
    enrolled_at = Column(DateTime(timezone=True), default=now)
    user = relationship("User", back_populates="enrollments", foreign_keys=[user_id])
    course = relationship("Course", back_populates="enrollments")

class Attendance(Base):
    __tablename__ = "attendance"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    course_id = Column(Integer, ForeignKey("courses.id"))
    date = Column(DateTime(timezone=True), default=now)
    present = Column(Boolean, default=True)
    marked_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    user = relationship("User", back_populates="attendance", foreign_keys=[user_id])
    course = relationship("Course", back_populates="attendance")

class Assessment(Base):
    __tablename__ = "assessments"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    course_id = Column(Integer, ForeignKey("courses.id"))
    title = Column(String)
    score = Column(Float)
    max_score = Column(Float, default=100.0)
    taken_at = Column(DateTime(timezone=True), default=now)
    user = relationship("User", back_populates="assessments")
    course = relationship("Course", back_populates="assessments")

class Certificate(Base):
    __tablename__ = "certificates"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    course_id = Column(Integer, ForeignKey("courses.id"))
    issued_at = Column(DateTime(timezone=True), default=now)
    verified = Column(Boolean, default=True)
    issued_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    user = relationship("User", back_populates="certificates", foreign_keys=[user_id])
    course = relationship("Course", back_populates="certificates")

class Video(Base):
    __tablename__ = "videos"
    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"))
    title = Column(String, nullable=False)
    youtube_url = Column(String, nullable=True)
    file_path = Column(String, nullable=True)
    order = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), default=now)
    course = relationship("Course", back_populates="videos")
    watches = relationship("VideoWatch", back_populates="video")

class VideoWatch(Base):
    __tablename__ = "video_watches"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    video_id = Column(Integer, ForeignKey("videos.id"))
    course_id = Column(Integer, ForeignKey("courses.id"))
    watched_at = Column(DateTime(timezone=True), default=now)
    user = relationship("User", back_populates="video_watches")
    video = relationship("Video", back_populates="watches")

class Assignment(Base):
    __tablename__ = "assignments"
    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"))
    title = Column(String, nullable=False)
    description = Column(Text)
    google_form_url = Column(String, nullable=True)
    due_date = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), default=now)
    course = relationship("Course", back_populates="assignments")
    submissions = relationship("AssignmentSubmission", back_populates="assignment")

class AssignmentSubmission(Base):
    __tablename__ = "assignment_submissions"
    id = Column(Integer, primary_key=True, index=True)
    assignment_id = Column(Integer, ForeignKey("assignments.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    file_path = Column(String, nullable=True)
    note = Column(Text, nullable=True)
    grade = Column(Float, nullable=True)
    feedback = Column(Text, nullable=True)
    submitted_at = Column(DateTime(timezone=True), default=now)
    graded_at = Column(DateTime(timezone=True), nullable=True)
    assignment = relationship("Assignment", back_populates="submissions")
    user = relationship("User", back_populates="submissions")

class Quiz(Base):
    __tablename__ = "quizzes"
    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"))
    title = Column(String, nullable=False)
    google_form_url = Column(String, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), default=now)
    course = relationship("Course", back_populates="quizzes")
    questions = relationship("QuizQuestion", back_populates="quiz")
    attempts = relationship("QuizAttempt", back_populates="quiz")

class QuizQuestion(Base):
    __tablename__ = "quiz_questions"
    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id"))
    question = Column(Text, nullable=False)
    option_a = Column(String, nullable=False)
    option_b = Column(String, nullable=False)
    option_c = Column(String, nullable=False)
    option_d = Column(String, nullable=False)
    correct = Column(String, nullable=False)
    quiz = relationship("Quiz", back_populates="questions")

class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    score = Column(Float, default=0.0)
    total = Column(Integer, default=0)
    answers = Column(Text, nullable=True)
    attempted_at = Column(DateTime(timezone=True), default=now)
    quiz = relationship("Quiz", back_populates="attempts")
    user = relationship("User", back_populates="quiz_attempts")

class Referral(Base):
    __tablename__ = "referrals"
    id = Column(Integer, primary_key=True, index=True)
    referrer_id = Column(Integer, ForeignKey("users.id"))
    referred_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), default=now)

class Announcement(Base):
    __tablename__ = "announcements"
    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"))
    title = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), default=now)
    course = relationship("Course", back_populates="announcements")

class Payment(Base):
    __tablename__ = "payments"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    course_id = Column(Integer, ForeignKey("courses.id"))
    amount = Column(Float, nullable=False)
    platform_fee = Column(Float, default=5.0)
    teacher_amount = Column(Float, default=0.0)
    razorpay_order_id = Column(String, nullable=True)
    razorpay_payment_id = Column(String, nullable=True)
    status = Column(String, default="created")
    teacher_paid = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=now)
    user = relationship("User", back_populates="payments")
    course = relationship("Course", back_populates="payments")

class AITutorMessage(Base):
    __tablename__ = "ai_tutor_messages"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    role = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=now)

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    title = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    type = Column(String, default="general")
    read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=now)

class CourseRating(Base):
    __tablename__ = "course_ratings"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    course_id = Column(Integer, ForeignKey("courses.id"))
    rating = Column(Integer, nullable=False)
    review = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=now)

class Discussion(Base):
    __tablename__ = "discussions"
    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    parent_id = Column(Integer, ForeignKey("discussions.id"), nullable=True)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=now)

class StudyStreak(Base):
    __tablename__ = "study_streaks"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    current_streak = Column(Integer, default=0)
    longest_streak = Column(Integer, default=0)
    last_study_date = Column(DateTime(timezone=True), nullable=True)
    total_days = Column(Integer, default=0)
    updated_at = Column(DateTime(timezone=True), default=now)

class StudentNote(Base):
    __tablename__ = "student_notes"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    course_id = Column(Integer, ForeignKey("courses.id"))
    video_id = Column(Integer, ForeignKey("videos.id"), nullable=True)
    content = Column(Text, nullable=False)
    timestamp = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=now)

class CouponCode(Base):
    __tablename__ = "coupon_codes"
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True, nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=True)
    discount_percent = Column(Float, nullable=False)
    max_uses = Column(Integer, default=100)
    used_count = Column(Integer, default=0)
    created_by = Column(Integer, ForeignKey("users.id"))
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=now)

class LiveClass(Base):
    __tablename__ = "live_classes"
    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"))
    title = Column(String, nullable=False)
    meet_link = Column(String, nullable=False)
    scheduled_at = Column(DateTime(timezone=True), nullable=False)
    duration_mins = Column(Integer, default=60)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), default=now)

class Wishlist(Base):
    __tablename__ = "wishlists"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    course_id = Column(Integer, ForeignKey("courses.id"))
    created_at = Column(DateTime(timezone=True), default=now)

class UserProfile(Base):
    __tablename__ = "user_profiles"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    avatar_url = Column(String, nullable=True)
    bio = Column(Text, nullable=True)
    linkedin = Column(String, nullable=True)
    twitter = Column(String, nullable=True)
    website = Column(String, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=now)


# ───────── Subscription models (monthly plans for coaching institutes) ─────────

class SubscriptionPlan(Base):
    """A monthly plan sold by an institute (teacher account).
    One plan unlocks ALL courses owned by that institute."""
    __tablename__ = "subscription_plans"
    id = Column(Integer, primary_key=True, index=True)
    institute_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    price_monthly = Column(Float, nullable=False)
    duration_days = Column(Integer, default=30)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=now)

class Subscription(Base):
    """A student's subscription to a plan. Renewals extend expires_at."""
    __tablename__ = "subscriptions"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    plan_id = Column(Integer, ForeignKey("subscription_plans.id"), nullable=False)
    status = Column(String, default="active")  # active | expired
    started_at = Column(DateTime(timezone=True), default=now)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    reminded = Column(Boolean, default=False)  # 3-day expiry reminder sent?

class SubscriptionPayment(Base):
    """One row per successful payment (first purchase and every renewal)."""
    __tablename__ = "subscription_payments"
    id = Column(Integer, primary_key=True, index=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    plan_id = Column(Integer, ForeignKey("subscription_plans.id"))
    institute_id = Column(Integer, ForeignKey("users.id"))
    amount = Column(Float, nullable=False)
    platform_fee = Column(Float, default=0.0)
    institute_amount = Column(Float, default=0.0)
    razorpay_order_id = Column(String, nullable=True)
    razorpay_payment_id = Column(String, unique=True, nullable=True)
    created_at = Column(DateTime(timezone=True), default=now)

class SubscriptionEnrollment(Base):
    """Tracks enrollments created BY a subscription, so only those are removed
    on expiry. saved_progress restores the student's progress on renewal."""
    __tablename__ = "subscription_enrollments"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    course_id = Column(Integer, ForeignKey("courses.id"))
    plan_id = Column(Integer, ForeignKey("subscription_plans.id"))
    saved_progress = Column(Float, default=0.0)
    active = Column(Boolean, default=True)
