"""Autentificare comună pentru cititori, creatori și administratori."""

import re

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
except ImportError:
    from access_sessions import ACCESS_COOKIE_NAME, AccessSessionService, clear_access_cookie, set_access_cookie
    from api_dependencies import get_db
    from authentication import authenticate_user, hash_password
    from authorization import get_active_admin
    from models import Utilizatori


router = APIRouter(prefix='/api/cont', tags=['Cont'])


class LoginData(BaseModel):
    identificator: str = Field(min_length=1, max_length=100)
    parola: str = Field(min_length=1, max_length=256)


class RegisterData(BaseModel):
    nume_utilizator: str = Field(min_length=1, max_length=50)
    email: str = Field(min_length=3, max_length=100)
    parola: str = Field(min_length=10, max_length=256)


def user_data(db: Session, user: Utilizatori) -> dict:
    return {'id': user.id, 'nume_utilizator': user.nume_utilizator,
            'email': user.email, 'este_admin': bool(get_active_admin(db, user.id))}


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
