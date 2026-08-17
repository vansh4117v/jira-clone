from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from config.db import Base, SessionLocal, engine
from exceptions.handlers import register_exception_handlers
from routers.auth import router as auth_router
from routers.attachments import tasks_router as attachment_tasks_router
from routers.attachments import attachments_router as attachments_router
from routers.invitations import router as invitations_router
from routers.labels import router as labels_router
from routers.notifications import router as notifications_router
from routers.projects import router as projects_router
from routers.sprints import router as sprints_router
from routers.tasks import router as tasks_router
from services.due_task_cron import DueTaskCronService
from config.settings import settings
import models  # Import all models to ensure they are registered with SQLAlchemy

scheduler = AsyncIOScheduler()


async def scheduled_due_tasks_job():
    db = SessionLocal()
    try:
        service = DueTaskCronService(db)
        await service.run_due_tasks_check()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.add_job(scheduled_due_tasks_job, "interval", hours=24)
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.allowed_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

# Base.metadata.create_all(bind=engine)  # Using Alembic for migrations
app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(projects_router, prefix="/projects", tags=["projects"])
app.include_router(sprints_router, prefix="/sprints", tags=["sprints"])
app.include_router(invitations_router, prefix="/invitations", tags=["invitations"])
app.include_router(tasks_router, prefix="/tasks", tags=["tasks"])
app.include_router(attachment_tasks_router, prefix="/tasks", tags=["attachments"])
app.include_router(attachments_router, prefix="/attachments", tags=["attachments"])
app.include_router(labels_router, prefix="/labels", tags=["labels"])
app.include_router(notifications_router, prefix="/notifications", tags=["notifications"])


@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok"}
