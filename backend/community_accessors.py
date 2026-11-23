"""Operații administrative pentru recenzii și comentarii."""

try:
    from .crud import commit_or_raise
    from .models import Comentarii, Recenzii
except ImportError:
    from crud import commit_or_raise
    from models import Comentarii, Recenzii


class RecenziiAccessor:
    def __init__(self, db_session):
        self.db = db_session

    def get_toate_recenziile(self):
        return self.db.query(Recenzii).filter(Recenzii.este_sters.is_(False)).order_by(Recenzii.id.desc()).all()

    def get_recenzie_by_id(self, rec_id: int):
        return self.db.query(Recenzii).filter(Recenzii.id == rec_id, Recenzii.este_sters.is_(False)).first()

    def update_recenzie(self, rec_id: int, nota: int, text_comentariu: str):
        recenzie = self.get_recenzie_by_id(rec_id)
        if recenzie:
            recenzie.nota = nota
            recenzie.text_comentariu = text_comentariu
            commit_or_raise(self.db, 'Recenzia nu a putut fi actualizată.')
            self.db.refresh(recenzie)
        return recenzie

    def soft_delete(self, rec_id: int):
        recenzie = self.get_recenzie_by_id(rec_id)
        if recenzie:
            recenzie.este_sters = True
            commit_or_raise(self.db, 'Recenzia nu a putut fi ștearsă logic.')
        return recenzie


class ComentariiAccessor:
    def __init__(self, db_session):
        self.db = db_session

    def get_toate_comentariile(self):
        return self.db.query(Comentarii).filter(Comentarii.este_sters.is_(False)).order_by(Comentarii.id.desc()).all()

    def get_comentariu_by_id(self, com_id: int):
        return self.db.query(Comentarii).filter(Comentarii.id == com_id, Comentarii.este_sters.is_(False)).first()

    def update_comentariu(self, com_id: int, continut: str):
        comentariu = self.get_comentariu_by_id(com_id)
        if comentariu:
            comentariu.continut = continut
            commit_or_raise(self.db, 'Comentariul nu a putut fi actualizat.')
            self.db.refresh(comentariu)
        return comentariu

    def soft_delete(self, com_id: int):
        comentariu = self.get_comentariu_by_id(com_id)
        if comentariu:
            comentariu.este_sters = True
            commit_or_raise(self.db, 'Comentariul nu a putut fi șters logic.')
        return comentariu
