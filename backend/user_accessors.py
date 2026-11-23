"""Administrarea contului unificat, a granturilor și a profilului de creator."""

from sqlalchemy import func, or_

try:
    from .access_sessions import AccessSessionService
    from .authorization import ADMIN_ROLE, get_active_admin, grant_role, revoke_role
    from .crud import AdminOperationError, commit_or_raise
    from .models import ProfilAutor, Utilizatori, UtilizatorRol
except ImportError:
    from access_sessions import AccessSessionService
    from authorization import ADMIN_ROLE, get_active_admin, grant_role, revoke_role
    from crud import AdminOperationError, commit_or_raise
    from models import ProfilAutor, Utilizatori, UtilizatorRol


class UtilizatoriAccessor:
    def __init__(self, db_session):
        self.db = db_session

    def get_all_users(self):
        return self.db.query(Utilizatori).filter(Utilizatori.este_sters.is_(False)).all()

    def get_user_by_id(self, user_id: int):
        return self.db.query(Utilizatori).filter(
            Utilizatori.id == user_id, Utilizatori.este_sters.is_(False),
        ).first()

    def _active_identity_conflict(self, username: str, email: str, exclude_id: int | None = None):
        query = self.db.query(Utilizatori).filter(
            Utilizatori.este_sters.is_(False),
            or_(
                func.lower(Utilizatori.nume_utilizator) == username.strip().lower(),
                func.lower(Utilizatori.email) == email.strip().lower(),
            ),
        )
        return query.filter(Utilizatori.id != exclude_id).first() if exclude_id else query.first()

    def _has_other_active_admin(self, user_id: int) -> bool:
        return self.db.query(Utilizatori).join(
            UtilizatorRol, UtilizatorRol.id_utilizator == Utilizatori.id,
        ).filter(
            UtilizatorRol.cod_rol == ADMIN_ROLE,
            Utilizatori.este_sters.is_(False),
            Utilizatori.stare_cont == 'activ',
            Utilizatori.id != user_id,
        ).first() is not None

    def _ensure_creator_profile(self, user_id: int) -> None:
        if not self.db.get(ProfilAutor, user_id):
            self.db.add(ProfilAutor(id_utilizator=user_id, stare_creator='nevalidat'))

    def _apply_legacy_role_selection(self, user: Utilizatori, selected_role: str) -> None:
        if selected_role == 'admin':
            grant_role(self.db, user.id, ADMIN_ROLE)
        elif get_active_admin(self.db, user.id):
            if not self._has_other_active_admin(user.id):
                raise AdminOperationError('Nu poate fi retras dreptul ultimului administrator activ.')
            revoke_role(self.db, user.id, ADMIN_ROLE)
        if selected_role == 'autor':
            self._ensure_creator_profile(user.id)
        user.rol = selected_role

    def add_entity(self, nume_utilizator: str, email: str, parola_hash: str, rol: str, telefon: str, adresa: str, data_nasterii):
        if self._active_identity_conflict(nume_utilizator, email):
            raise AdminOperationError('Există deja un utilizator activ cu acest nume sau email.')
        user = Utilizatori(
            nume_utilizator=nume_utilizator, email=email, parola_hash=parola_hash, rol=rol,
            telefon=telefon, adresa=adresa, data_nasterii=data_nasterii,
        )
        self.db.add(user)
        self.db.flush()
        self._apply_legacy_role_selection(user, rol)
        commit_or_raise(self.db, 'Utilizatorul nu a putut fi creat.')
        self.db.refresh(user)
        return user

    def update_entity(self, user_id: int, nume_utilizator: str, email: str, rol: str, telefon: str, adresa: str, data_nasterii):
        user = self.get_user_by_id(user_id)
        if not user:
            return None
        if self._active_identity_conflict(nume_utilizator, email, exclude_id=user_id):
            raise AdminOperationError('Există deja un utilizator activ cu acest nume sau email.')
        user.nume_utilizator = nume_utilizator
        user.email = email
        user.telefon = telefon
        user.adresa = adresa
        user.data_nasterii = data_nasterii
        self._apply_legacy_role_selection(user, rol)
        commit_or_raise(self.db, 'Utilizatorul nu a putut fi actualizat.')
        self.db.refresh(user)
        return user

    def soft_delete(self, user_id: int):
        user = self.get_user_by_id(user_id)
        if not user:
            return None
        if get_active_admin(self.db, user.id) and not self._has_other_active_admin(user.id):
            raise AdminOperationError('Nu poate fi șters ultimul administrator activ.')
        user.este_sters = True
        AccessSessionService(self.db).revoke_user_sessions(user.id)
        commit_or_raise(self.db, 'Utilizatorul nu a putut fi șters logic.')
        return user
