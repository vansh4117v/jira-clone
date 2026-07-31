from fastapi import FastAPI

from config.db import Base, engine
from routers.auth import router as auth_router
import models  # Import all models to ensure they are registered with SQLAlchemy
app = FastAPI()

Base.metadata.create_all(bind=engine)
app.include_router(auth_router, prefix="/auth", tags=["auth"])


@app.get("/")
async def root():
    return {"message": "Hello World"}
