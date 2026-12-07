"""Reguli de acces pentru catalogul public și reader-ul guest."""

from sqlalchemy.orm import Session, joinedload, selectinload

try:
    from .models import Capitole, Carti, SesiuniAcces, VizualizariCapitole
except ImportError:
    from models import Capitole, Carti, SesiuniAcces, VizualizariCapitole


class CapitolBlocatError(Exception):
    pass


class CatalogPublicService:
    def __init__(self, db: Session, cache=None):
        self.db = db
        self.cache = cache

    def get_catalog_snapshot(self):
        def load():
            return [{
                'id': book.id, 'titlu': book.titlu, 'descriere': book.descriere,
                'url_imagine_coperta': book.url_imagine_coperta,
                'autor': book.utilizatori.nume_utilizator if book.utilizatori else None,
                'categorii': [category.nume for category in book.categorii], 'capitole': [],
            } for book in self.get_carti_publicate()]
        return self.cache.get_or_load('catalog:books', load) if self.cache else load()

    def get_carti_publicate(self) -> list[Carti]:
        return self.db.query(Carti).options(
            joinedload(Carti.utilizatori),
            selectinload(Carti.categorii),
        ).filter(Carti.stare == 'publicat', Carti.este_sters.is_(False)).order_by(Carti.data_crearii.desc()).all()

    def get_carte_publicata(self, carte_id: int) -> Carti | None:
        return self.db.query(Carti).options(
            joinedload(Carti.utilizatori),
            selectinload(Carti.categorii),
            selectinload(Carti.capitole),
        ).filter(Carti.id == carte_id, Carti.stare == 'publicat', Carti.este_sters.is_(False)).first()

    def get_capitol_gratuit(self, capitol_id: int) -> Capitole | None:
        capitol = self.db.query(Capitole).options(joinedload(Capitole.carti)).join(Carti).filter(
            Capitole.id == capitol_id,
            Capitole.stare == 'publicat',
            Capitole.este_sters.is_(False),
            Carti.stare == 'publicat',
            Carti.este_sters.is_(False),
        ).first()
        if capitol and not capitol.este_gratuit:
            raise CapitolBlocatError
        return capitol

    def inregistreaza_vizualizare(self, capitol: Capitole, sesiune: SesiuniAcces) -> None:
        self.db.add(VizualizariCapitole(
            id_capitol=capitol.id,
            id_utilizator=sesiune.id_utilizator,
            id_sesiune_acces=sesiune.id,
        ))
        self.db.commit()
