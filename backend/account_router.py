"""Autentificare comună pentru cititori, creatori și administratori."""

import re
from decimal import Decimal
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

try:
    from .access_sessions import ACCESS_COOKIE_NAME, AccessSessionService, clear_access_cookie, set_access_cookie
    from .api_dependencies import get_db
    from .authentication import authenticate_user, hash_password
    from .authorization import get_active_admin
    from .models import Utilizatori
    from .services.author_finance import AuthorFinanceService
except ImportError:
    from access_sessions import ACCESS_COOKIE_NAME, AccessSessionService, clear_access_cookie, set_access_cookie
    from api_dependencies import get_db
    from authentication import authenticate_user, hash_password
    from authorization import get_active_admin
    from models import Utilizatori
    from services.author_finance import AuthorFinanceService


def same_origin(request: Request) -> None:
    origin = request.headers.get('origin')
    if origin and urlsplit(origin).netloc.lower() != request.headers.get('host', '').lower():
        raise HTTPException(403, 'Origine nepermisă.')
    if request.method == 'POST' and not request.headers.get('content-type', '').lower().startswith('application/json'):
        raise HTTPException(415, 'Este necesar conținut JSON.')


router = APIRouter(prefix='/api/cont', tags=['Cont'], dependencies=[Depends(same_origin)])


class LoginData(BaseModel):
    identificator: str = Field(min_length=1, max_length=100)
    parola: str = Field(min_length=1, max_length=256)


class RegisterData(BaseModel):
    nume_utilizator: str = Field(min_length=1, max_length=50)
    email: str = Field(min_length=3, max_length=100)
    parola: str = Field(min_length=10, max_length=256)


class WithdrawalData(BaseModel):
    suma: Decimal = Field(gt=0, max_digits=10, decimal_places=2, allow_inf_nan=False)


def user_data(db: Session, user: Utilizatori) -> dict:
    return {'id': user.id, 'nume_utilizator': user.nume_utilizator,
            'email': user.email, 'puncte': user.puncte or 0, 'este_admin': bool(get_active_admin(db, user.id))}


@router.get('/me')
def current_user(request: Request, db: Session = Depends(get_db)):
    session = AccessSessionService(db).get_active_session(request.cookies.get(ACCESS_COOKIE_NAME))
    if not session or not session.id_utilizator:
        return {'utilizator': None}
    user = db.query(Utilizatori).filter(
        Utilizatori.id == session.id_utilizator, Utilizatori.este_sters.is_(False),
        Utilizatori.stare_cont == 'activ',
    ).first()
    return {'utilizator': user_data(db, user) if user else None}


@router.post('/inregistrare', status_code=201)
def register(payload: RegisterData, db: Session = Depends(get_db)):
    name = payload.nume_utilizator.strip()
    email = payload.email.strip().lower()
    if not name or '@' in name or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
        raise HTTPException(422, 'Introdu un nume fără @ și o adresă de email validă.')
    existing = db.query(Utilizatori).filter(
        Utilizatori.este_sters.is_(False),
        or_(func.lower(Utilizatori.nume_utilizator) == name.lower(), func.lower(Utilizatori.email) == email),
    ).first()
    if existing:
        raise HTTPException(409, 'Numele de utilizator sau emailul este deja folosit.')
    user = Utilizatori(nume_utilizator=name, email=email, parola_hash=hash_password(payload.parola),
                       rol='cititor', stare_cont='activ')
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, 'Numele de utilizator sau emailul este deja folosit.') from exc
    return {'mesaj': 'Contul a fost creat. Te poți autentifica.'}


@router.post('/login')
def login(payload: LoginData, request: Request, response: Response, db: Session = Depends(get_db)):
    user = authenticate_user(db, payload.identificator, payload.parola)
    if not user:
        raise HTTPException(401, 'Date de autentificare invalide.')
    token = AccessSessionService(db).authenticate_session(request.cookies.get(ACCESS_COOKIE_NAME), user.id)
    set_access_cookie(response, token)
    return {'utilizator': user_data(db, user)}


@router.post('/logout')
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    AccessSessionService(db).revoke_session(request.cookies.get(ACCESS_COOKIE_NAME))
    clear_access_cookie(response)
    return {'mesaj': 'Sesiunea a fost închisă.'}


def require_user(request: Request, db: Session = Depends(get_db)) -> Utilizatori:
    session = AccessSessionService(db).get_active_session(request.cookies.get(ACCESS_COOKIE_NAME))
    user = db.query(Utilizatori).filter(
        Utilizatori.id == session.id_utilizator if session else False,
        Utilizatori.este_sters.is_(False), Utilizatori.stare_cont == 'activ',
    ).first()
    if not user:
        raise HTTPException(401, 'Autentificare necesară.')
    return user


@router.get('/finante')
def my_finances(user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    dashboard = AuthorFinanceService(db).get_dashboard(user.id)
    if not dashboard:
        raise HTTPException(404, 'Nu există un profil de creator activ pentru acest cont.')
    _, profile, balance, requests = dashboard
    return {
        'stare_creator': profile.stare_creator,
        'stare_verificare': profile.stare_verificare_retragere,
        'sold': {name: str(getattr(balance, name)) for name in (
            'in_asteptare', 'disponibil_brut', 'rezervat', 'platit', 'disponibil_pentru_retragere',
        )},
        'cereri': [{'id': item.id, 'suma': str(item.suma), 'stare': item.stare,
                    'data_crearii': item.data_crearii, 'expira_la': item.expira_la} for item in requests],
    }


@router.post('/finante/retrageri', status_code=201)
def request_withdrawal(payload: WithdrawalData, user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    withdrawal = AuthorFinanceService(db).request_withdrawal(user.id, payload.suma)
    return {'id': withdrawal.id, 'stare': withdrawal.stare}


@router.post('/finante/verificare')
def request_creator_verification(user: Utilizatori = Depends(require_user), db: Session = Depends(get_db)):
    profile = AuthorFinanceService(db).request_verification(user.id)
    return {'stare_verificare': profile.stare_verificare_retragere}
