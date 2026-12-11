"""Abonamente simulate pentru contul curent."""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID
from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

try:
    from ..account_router import require_user, same_origin
    from ..api_dependencies import get_db
    from ..models import IstoricAbonamente, NiveleAbonament, Utilizatori
    from ..services.subscriptions import activate_subscription
except ImportError:
    from account_router import require_user, same_origin
    from api_dependencies import get_db
    from models import IstoricAbonamente, NiveleAbonament, Utilizatori
    from services.subscriptions import activate_subscription

router = APIRouter(prefix='/api/cont/abonamente', tags=['Abonamente simulate'], dependencies=[Depends(same_origin)])


class SubscriptionOrder(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id_nivel: int = Field(gt=0)
    pret_ron: Decimal = Field(ge=0, max_digits=10, decimal_places=2, allow_inf_nan=False)
    cheie: UUID


@router.get('')
def list_subscriptions(user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    levels = db.query(NiveleAbonament).filter(NiveleAbonament.este_sters.is_(False)).order_by(NiveleAbonament.pret_real).all()
    active = db.query(IstoricAbonamente).filter(IstoricAbonamente.id_utilizator == user.id,
        IstoricAbonamente.stare == 'activ', IstoricAbonamente.data_sfarsit > datetime.now(UTC)).first()
    return {'niveluri': [{'id': level.id, 'nume': level.nume, 'pret_ron': str(level.pret_real),
                          'puncte': int(Decimal(level.pret_real) * 10)} for level in levels if level.pret_real >= Decimal('0.10')],
            'activ': {'id_nivel': active.id_nivel, 'expira_la': active.data_sfarsit} if active else None}


@router.post('/activare')
def activate(payload: SubscriptionOrder, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    return activate_subscription(db, user.id, payload.id_nivel, payload.pret_ron, str(payload.cheie))
