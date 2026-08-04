from typing import Annotated

from fastapi import APIRouter, Depends, status

from dependencies.dependencies import checkAccessForLabel, get_label_service
from schemas.label import LabelResponse
from services.label import LabelService

router = APIRouter()


@router.delete(
    "/{label_id}", response_model=LabelResponse, status_code=status.HTTP_200_OK
)
def delete_label(
    label: checkAccessForLabel,
    label_service: Annotated[LabelService, Depends(get_label_service)],
):
    """
    Delete a label by ID.
    """
    return label_service.delete_label(label)
