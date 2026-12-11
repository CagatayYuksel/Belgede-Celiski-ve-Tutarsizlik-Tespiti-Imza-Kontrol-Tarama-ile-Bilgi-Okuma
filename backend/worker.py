
from backend.db import SessionLocal
from backend.models import Job
from datetime import datetime, timezone


def claim_next_job():
    db = SessionLocal()

    try:
        job = (
            db.query(Job)
            .filter(Job.status == "queued")
            .order_by(Job.id.asc())
            .first()
        )

        if job is None:
            return None

        job.status = "processing"
        job.stage = "starting"
        job.started_at = datetime.now(timezone.utc)

        job.document.status = "processing"

        job_id = job.id

        db.commit()

        return job_id

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    job_id = claim_next_job()

    if job_id is None:
        print("Kuyrukta bekleyen iş bulunamadı.")
    else:
        print(f"İş başarıyla alındı. Job ID: {job_id}")


def complete_job(job_id: int):
    db = SessionLocal()

    try:
        job = db.query(Job).filter(Job.id == job_id).first()

        if job is None:
            return False

        job.status = "completed"
        job.stage = "completed"
        job.finished_at = datetime.now(timezone.utc)
        job.error_code = None
        job.error_message = None

        job.document.status = "completed"

        db.commit()
        return True

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def fail_job(job_id: int, error_message: str):
    db = SessionLocal()

    try:
        job = db.query(Job).filter(Job.id == job_id).first()

        if job is None:
            return False

        job.status = "failed"
        job.stage = "failed"
        job.finished_at = datetime.now(timezone.utc)
        job.error_code = "PROCESSING_ERROR"
        job.error_message = error_message

        job.document.status = "failed"

        db.commit()
        return True

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
