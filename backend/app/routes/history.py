from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import HistoryDetail, HistoryItem
from app.services import groundwater

router = APIRouter(prefix="/history", tags=["history"])


@router.get("", response_model=list[HistoryItem])
def list_history(db: Session = Depends(get_db)) -> list[HistoryItem]:
    return groundwater.list_history(db)


@router.get("/{kind}/{item_id}", response_model=HistoryDetail)
def history_detail(kind: str, item_id: int, db: Session = Depends(get_db)) -> HistoryDetail:
    return HistoryDetail(**groundwater.get_history_detail(db, kind, item_id))


@router.delete("/{kind}/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_history(kind: str, item_id: int, db: Session = Depends(get_db)) -> None:
    groundwater.delete_history_item(db, kind, item_id)
