from __future__ import annotations

from sqlalchemy import Column, ForeignKey, Integer, Table

from config.db import Base

TaskLabel = Table(
    "task_labels",
    Base.metadata,
    Column(
        "task_id",
        Integer,
        ForeignKey("tasks.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    ),
    Column(
        "label_id",
        Integer,
        ForeignKey("labels.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    ),
)
