"""Drepturi suplimentare pentru un cont Creator Hub unificat."""

from sqlalchemy.orm import Session

try:
    from .models import Roluri, Utilizatori, UtilizatorRol
except ImportError:
    from models import Roluri, Utilizatori, UtilizatorRol


ADMIN_ROLE = 'admin'


def get_active_admin(db: Session, user_id: int) -> Utilizatori | None:
    return db.query(Utilizatori).join(
        UtilizatorRol, UtilizatorRol.id_utilizator == Utilizatori.id,
    ).filter(
        Utilizatori.id == user_id,
        Utilizatori.este_sters.is_(False),
        Utilizatori.stare_cont == 'activ',
        UtilizatorRol.cod_rol == ADMIN_ROLE,
    ).first()


def list_active_admins(db: Session) -> list[Utilizatori]:
    return db.query(Utilizatori).join(
        UtilizatorRol, UtilizatorRol.id_utilizator == Utilizatori.id,
    ).filter(
        Utilizatori.este_sters.is_(False),
        Utilizatori.stare_cont == 'activ',
        UtilizatorRol.cod_rol == ADMIN_ROLE,
    ).order_by(Utilizatori.nume_utilizator).all()


def grant_role(db: Session, user_id: int, role_code: str) -> None:
    if not db.get(Roluri, role_code):
        raise ValueError(f'Rolul {role_code!r} nu este configurat.')
    if not db.query(UtilizatorRol).filter(
        UtilizatorRol.id_utilizator == user_id,
        UtilizatorRol.cod_rol == role_code,
    ).first():
        db.add(UtilizatorRol(id_utilizator=user_id, cod_rol=role_code))


def revoke_role(db: Session, user_id: int, role_code: str) -> None:
    db.query(UtilizatorRol).filter(
        UtilizatorRol.id_utilizator == user_id,
        UtilizatorRol.cod_rol == role_code,
    ).delete(synchronize_session=False)
