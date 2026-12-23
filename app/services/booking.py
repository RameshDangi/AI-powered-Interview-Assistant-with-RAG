from datetime import date, time

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import InterviewBooking


def create_booking(db: Session, *, name: str, email: str, interview_date: date, interview_time: time) -> InterviewBooking:
    if interview_date < date.today():
        raise ValueError("Interview date must be today or a future date.")
    booking = InterviewBooking(
        name=name.strip(),
        email=email.lower().strip(),
        interview_date=interview_date,
        interview_time=interview_time,
    )
    db.add(booking)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ValueError("A booking already exists for this email and time slot.") from exc
    db.refresh(booking)
    return booking
