"""Pachete și comenzi simulate de puncte."""

from uuid import UUID
from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

try:
    from ..account_router import require_user, same_origin
    from ..api_dependencies import get_db
    from ..models import Utilizatori
    from ..services.point_purchases import PACKAGES, purchase_points
except ImportError:
    from account_router import require_user, same_origin
    from api_dependencies import get_db
    from models import Utilizatori
    from services.point_purchases import PACKAGES, purchase_points

router = APIRouter(prefix='/api/cont/puncte', tags=['Puncte simulate'], dependencies=[Depends(same_origin)])


class PurchaseData(BaseModel):
    model_config = ConfigDict(extra='forbid')
    puncte: int
    cheie: UUID


@router.get('/pachete')
def packages():
    return [{'puncte': points, 'pret_ron': str(price)} for points, price in PACKAGES.items()]


@router.post('/achizitie')
def buy(payload: PurchaseData, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    return purchase_points(db, user.id, payload.puncte, str(payload.cheie))
