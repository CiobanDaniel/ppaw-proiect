"""Autentificare locală pentru panoul administrativ.

Parolele sunt derivate cu ``hashlib.scrypt`` din biblioteca standard; nu sunt
stocate și nu sunt comparate în clar.
"""

from __future__ import annotations

import base64
from datetime import date
import hashlib
import hmac
import os

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

try:
    from .authorization import ADMIN_ROLE
    from .models import Utilizatori, UtilizatorRol
except ImportError:
    from authorization import ADMIN_ROLE
    from models import Utilizatori, UtilizatorRol


_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1
_SALT_SIZE = 16


def hash_password(password: str) -> str:
    if len(password) < 10:
        raise ValueError('Parola trebuie să aibă cel puțin 10 caractere.')
    salt = os.urandom(_SALT_SIZE)
    derived_key = hashlib.scrypt(password.encode('utf-8'), salt=salt, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P)
    return 'scrypt${}${}${}${}${}'.format(
        _SCRYPT_N,
        _SCRYPT_R,
        _SCRYPT_P,
        base64.b64encode(salt).decode('ascii'),
        base64.b64encode(derived_key).decode('ascii'),
    )


def verify_password(password: str, encoded_password: str) -> bool:
    try:
        algorithm, n, r, p, salt, expected = encoded_password.split('$')
        if algorithm != 'scrypt':
            return False
        derived_key = hashlib.scrypt(
            password.encode('utf-8'),
            salt=base64.b64decode(salt),
            n=int(n),
            r=int(r),
            p=int(p),
        )
        return hmac.compare_digest(derived_key, base64.b64decode(expected))
    except (ValueError, TypeError, base64.binascii.Error):
        return False


def authenticate_admin(db: Session, identifier: str, password: str) -> Utilizatori | None:
    user = authenticate_user(db, identifier, password)
    if not user:
        return None
    admin = db.query(Utilizatori).join(UtilizatorRol).filter(
        Utilizatori.id == user.id, UtilizatorRol.cod_rol == ADMIN_ROLE,
    ).first()
    return admin


def authenticate_user(db: Session, identifier: str, password: str) -> Utilizatori | None:
    identifier = identifier.strip().lower()
    users = db.query(Utilizatori).filter(
        Utilizatori.este_sters.is_(False),
        Utilizatori.stare_cont == 'activ',
        or_(func.lower(Utilizatori.nume_utilizator) == identifier, func.lower(Utilizatori.email) == identifier),
    ).limit(2).all()
    if len(users) != 1 or not verify_password(password, users[0].parola_hash):
        return None
    user = users[0]
    user.data_ultimei_logari = date.today()
    db.commit()
    db.refresh(user)
    return user
