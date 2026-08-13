from typing import Annotated

from fastapi import APIRouter, Depends, status

from dependencies.dependencies import CurrentUser, get_notification_service
from schemas.notification import NotificationResponse
from services.notification import NotificationService

router = APIRouter()


@router.get(
    "", response_model=list[NotificationResponse], status_code=status.HTTP_200_OK
)
def get_notifications(
    current_user: CurrentUser,
    notification_service: Annotated[
        NotificationService, Depends(get_notification_service)
    ],
):
    return notification_service.get_user_notifications(user_id=current_user.id)


@router.get(
    "/unread-count",
    response_model=dict,
    status_code=status.HTTP_200_OK,
)
def get_unread_count(
    current_user: CurrentUser,
    notification_service: Annotated[
        NotificationService, Depends(get_notification_service)
    ],
):
    count = notification_service.get_unread_count(user_id=current_user.id)
    return {"count": count}


@router.patch(
    "/read-all",
    response_model=list[NotificationResponse],
    status_code=status.HTTP_200_OK,
)
def mark_all_read(
    current_user: CurrentUser,
    notification_service: Annotated[
        NotificationService, Depends(get_notification_service)
    ],
):
    return notification_service.mark_all_as_read(user_id=current_user.id)


@router.patch(
    "/{notification_id}",
    response_model=NotificationResponse,
    status_code=status.HTTP_200_OK,
)
def mark_notification_read(
    notification_id: int,
    current_user: CurrentUser,
    notification_service: Annotated[
        NotificationService, Depends(get_notification_service)
    ],
):
    return notification_service.mark_as_read(
        notification_id=notification_id, user_id=current_user.id
    )

