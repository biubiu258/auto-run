from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy.orm import Session
import logging
from .database import SessionLocal
from .models import Job, ScheduleType, TriggerType
from .run_manager import run_manager

logger = logging.getLogger(__name__)


class SchedulerService:
    def __init__(self):
        self.scheduler = BackgroundScheduler()

    def start(self):
        self.scheduler.start()
        self._load_jobs()

    def shutdown(self):
        self.scheduler.shutdown()

    def _load_jobs(self):
        db: Session = SessionLocal()
        for job in db.query(Job).filter(Job.enabled == True).all():
            self.add_job(job)
        db.close()

    def add_job(self, job: Job):
        trigger = self._build_trigger(job)
        self.scheduler.add_job(self._run_job, trigger, args=[job.id], id=job.id, replace_existing=True)
        logger.info("Registered job %s", job.name)

    def remove_job(self, job_id: str):
        try:
            self.scheduler.remove_job(job_id)
        except Exception:
            pass

    def update_job(self, job: Job):
        self.remove_job(job.id)
        if job.enabled:
            self.add_job(job)

    def _build_trigger(self, job: Job):
        if job.schedule_type == ScheduleType.cron:
            return CronTrigger.from_crontab(job.cron_expr or "*")
        elif job.schedule_type == ScheduleType.interval:
            return IntervalTrigger(seconds=job.interval_seconds or 60)
        else:
            return IntervalTrigger(seconds=job.interval_seconds or 60)

    def _run_job(self, job_id: str):
        db: Session = SessionLocal()
        job = db.query(Job).get(job_id)
        if not job:
            return
        try:
            run_manager.start_run(job, TriggerType.schedule)
        except ValueError:
            logger.warning("Job %s already running, skip", job.name)
        finally:
            db.close()


global_scheduler = SchedulerService()
