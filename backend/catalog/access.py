"""Deblocarea unui capitol publicat pentru contul curent."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

try:
    from ..account_router import require_user, same_origin
    from ..api_dependencies import get_db
    from ..models import Utilizatori
    from ..services.chapter_access import unlock_chapter
    from ..services.point_revenue import refund_chapter
except ImportError:
    from account_router import require_user, same_origin
    from api_dependencies import get_db
    from models import Utilizatori
    from services.chapter_access import unlock_chapter
    from services.point_revenue import refund_chapter

router = APIRouter(prefix='/api/v1/capitole', tags=['Acces'], dependencies=[Depends(same_origin)])


class UnlockRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    cost_puncte: int = Field(ge=0, le=2147483647)


@router.post('/{chapter_id}/deblocare')
def unlock(chapter_id: int, payload: UnlockRequest, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    return unlock_chapter(db, user.id, chapter_id, payload.cost_puncte)


@router.post('/{chapter_id}/rambursare')
def refund(chapter_id: int, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    return refund_chapter(db, user.id, chapter_id)
