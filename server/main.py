from fastapi import FastAPI

from config.db import Base, engine
from exceptions.handlers import register_exception_handlers
from routers.auth import router as auth_router
from routers.invitations import router as invitations_router
from routers.labels import router as labels_router
from routers.projects import router as projects_router
from routers.tasks import router as tasks_router
import models  # Import all models to ensure they are registered with SQLAlchemy

app = FastAPI()

register_exception_handlers(app)

Base.metadata.create_all(bind=engine)
app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(projects_router, prefix="/projects", tags=["projects"])
app.include_router(invitations_router, prefix="/invitations", tags=["invitations"])
app.include_router(tasks_router, prefix="/tasks", tags=["tasks"])
app.include_router(labels_router, prefix="/labels", tags=["labels"])


@app.get("/")
async def root():
    return {"message": "Hello World"}
