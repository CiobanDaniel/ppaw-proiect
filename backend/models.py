from typing import Optional
import datetime
import decimal

from sqlalchemy import Boolean, CheckConstraint, Column, Date, DateTime, ForeignKeyConstraint, Index, Integer, JSON, LargeBinary, Numeric, PrimaryKeyConstraint, String, Table, Text, UniqueConstraint, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass


class Categorii(Base):
    __tablename__ = 'categorii'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='categorii_pkey'),
        Index('uq_categorii_nume', text('lower(nume)'), unique=True),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nume: Mapped[str] = mapped_column(String(100), nullable=False)
    descriere: Mapped[Optional[str]] = mapped_column(Text)

    carti: Mapped[list['Carti']] = relationship('Carti', secondary='categorii_carti', back_populates='categorii')


class EvenimentePromotionale(Base):
    __tablename__ = 'evenimente_promotionale'
    __table_args__ = (
        CheckConstraint('recompensa_puncte >= 0', name='evenimente_recompensa_pozitiva_check'),
        CheckConstraint('data_sfarsit > data_inceput', name='evenimente_interval_valid_check'),
        PrimaryKeyConstraint('id', name='evenimente_promotionale_pkey'),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nume: Mapped[str] = mapped_column(String(100), nullable=False)
    recompensa_puncte: Mapped[int] = mapped_column(Integer, nullable=False)
    data_inceput: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False)
    data_sfarsit: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False)
    este_activ: Mapped[Optional[bool]] = mapped_column(Boolean, server_default=text('true'))


class NiveleAbonament(Base):
    __tablename__ = 'nivele_abonament'
    __table_args__ = (
        CheckConstraint('pret_real >= 0', name='nivele_pret_pozitiv_check'),
        PrimaryKeyConstraint('id', name='nivele_abonament_pkey'),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nume: Mapped[str] = mapped_column(String(50), nullable=False)
    pret_real: Mapped[decimal.Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    descriere_beneficii: Mapped[Optional[str]] = mapped_column(Text)
    este_sters: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text('false'))

    utilizatori: Mapped[list['Utilizatori']] = relationship('Utilizatori', back_populates='nivele_abonament')
    istoric_abonamente: Mapped[list['IstoricAbonamente']] = relationship('IstoricAbonamente', back_populates='nivele_abonament')


class SetariPlatforma(Base):
    __tablename__ = 'setari_platforma'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='setari_platforma_pkey'),
        Index('uq_setari_platforma_nume', text('lower(nume_setare)'), unique=True),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nume_setare: Mapped[str] = mapped_column(String(50), nullable=False)
    valoare_setare: Mapped[str] = mapped_column(String(255), nullable=False)
    data_actualizarii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))


class Roluri(Base):
    __tablename__ = 'roluri'

    cod: Mapped[str] = mapped_column(String(50), primary_key=True)
    descriere: Mapped[Optional[str]] = mapped_column(String(255))

    asignari: Mapped[list['UtilizatorRol']] = relationship('UtilizatorRol', back_populates='rol')


class UtilizatorRol(Base):
    __tablename__ = 'utilizator_roluri'
    __table_args__ = (
        ForeignKeyConstraint(['id_utilizator'], ['utilizatori.id'], ondelete='CASCADE', name='utilizator_roluri_id_utilizator_fkey'),
        ForeignKeyConstraint(['cod_rol'], ['roluri.cod'], ondelete='RESTRICT', name='utilizator_roluri_cod_rol_fkey'),
        PrimaryKeyConstraint('id_utilizator', 'cod_rol', name='utilizator_roluri_pkey'),
    )

    id_utilizator: Mapped[int] = mapped_column(Integer, primary_key=True)
    cod_rol: Mapped[str] = mapped_column(String(50), primary_key=True)
    data_acordarii: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False, server_default=text('CURRENT_TIMESTAMP'))

    utilizator: Mapped['Utilizatori'] = relationship('Utilizatori', back_populates='roluri_asignate')
    rol: Mapped['Roluri'] = relationship('Roluri', back_populates='asignari')


class ProfilAutor(Base):
    __tablename__ = 'profiluri_autori'
    __table_args__ = (
        CheckConstraint("stare_creator IN ('neactiv', 'nevalidat', 'activ', 'suspendat')", name='profiluri_autori_stare_creator_check'),
        CheckConstraint("stare_verificare_retragere IN ('neinceputa', 'in_verificare', 'verificat', 'respins', 'suspendat')", name='profiluri_autori_verificare_retragere_check'),
        ForeignKeyConstraint(['id_utilizator'], ['utilizatori.id'], ondelete='CASCADE', name='profiluri_autori_id_utilizator_fkey'),
        ForeignKeyConstraint(['id_admin_verificare'], ['utilizatori.id'], ondelete='SET NULL', name='profiluri_autori_id_admin_verificare_fkey'),
        PrimaryKeyConstraint('id_utilizator', name='profiluri_autori_pkey'),
    )

    id_utilizator: Mapped[int] = mapped_column(Integer, primary_key=True)
    stare_creator: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'neactiv'"))
    stare_verificare_retragere: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'neinceputa'"))
    data_activarii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    ultima_publicare_la: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    data_solicitarii_verificarii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    id_admin_verificare: Mapped[Optional[int]] = mapped_column(Integer)
    verificat_la: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    suspendat_la: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    observatii_verificare: Mapped[Optional[str]] = mapped_column(Text)

    utilizator: Mapped['Utilizatori'] = relationship(
        'Utilizatori', foreign_keys=[id_utilizator], back_populates='profil_autor', uselist=False,
    )
    admin_verificare: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', foreign_keys=[id_admin_verificare])


class Utilizatori(Base):
    __tablename__ = 'utilizatori'
    __table_args__ = (
        CheckConstraint("rol::text = ANY (ARRAY['cititor'::character varying, 'autor'::character varying, 'admin'::character varying]::text[])", name='utilizatori_rol_check'),
        CheckConstraint('puncte >= 0', name='utilizatori_puncte_non_negative_check'),
        ForeignKeyConstraint(['id_nivel_curent'], ['nivele_abonament.id'], ondelete='SET NULL', name='utilizatori_id_nivel_curent_fkey'),
        PrimaryKeyConstraint('id', name='utilizatori_pkey'),
        Index('uq_utilizatori_email_activ', text('lower(email)'), unique=True, postgresql_where=text('NOT este_sters')),
        Index('uq_utilizatori_nume_activ', text('lower(nume_utilizator)'), unique=True, postgresql_where=text('NOT este_sters')),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nume_utilizator: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[str] = mapped_column(String(100), nullable=False)
    parola_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    url_avatar: Mapped[Optional[str]] = mapped_column(String(255))
    # Câmp păstrat temporar pentru migrarea datelor vechi; noile drepturi folosesc utilizator_roluri/profiluri_autori.
    rol: Mapped[Optional[str]] = mapped_column(String(20), server_default=text("'cititor'::character varying"))
    stare_cont: Mapped[Optional[str]] = mapped_column(String(20), server_default=text("'activ'::character varying"))
    puncte: Mapped[Optional[int]] = mapped_column(Integer, server_default=text('0'))
    id_nivel_curent: Mapped[Optional[int]] = mapped_column(Integer)
    expira_pro_la: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    data_ultimei_logari: Mapped[Optional[datetime.date]] = mapped_column(Date)
    data_crearii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))
    adresa: Mapped[Optional[str]] = mapped_column(String(150))
    data_nasterii: Mapped[Optional[datetime.date]] = mapped_column(Date)
    telefon: Mapped[Optional[str]] = mapped_column(String(50), server_default=text("'Necompletat'::character varying"))
    este_sters: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text('false'))

    nivele_abonament: Mapped[Optional['NiveleAbonament']] = relationship('NiveleAbonament', back_populates='utilizatori')
    carti: Mapped[list['Carti']] = relationship('Carti', back_populates='utilizatori')
    cereri_retragere: Mapped[list['CereriRetragere']] = relationship('CereriRetragere', foreign_keys='[CereriRetragere.id_autor]', back_populates='utilizatori')
    cereri_retragere_procesate: Mapped[list['CereriRetragere']] = relationship('CereriRetragere', foreign_keys='[CereriRetragere.id_admin_procesare]', back_populates='admin_procesare')
    notificari: Mapped[list['Notificari']] = relationship('Notificari', back_populates='utilizatori')
    plati: Mapped[list['Plati']] = relationship('Plati', foreign_keys='[Plati.id_utilizator]', back_populates='utilizatori')
    plati_rambursate: Mapped[list['Plati']] = relationship('Plati', foreign_keys='[Plati.id_admin_rambursare]', back_populates='admin_rambursare')
    rapoarte_continut_id_admin_rezolvare: Mapped[list['RapoarteContinut']] = relationship('RapoarteContinut', foreign_keys='[RapoarteContinut.id_admin_rezolvare]', back_populates='utilizatori')
    rapoarte_continut_id_raportor: Mapped[list['RapoarteContinut']] = relationship('RapoarteContinut', foreign_keys='[RapoarteContinut.id_raportor]', back_populates='utilizatori_')
    tranzactii_puncte: Mapped[list['TranzactiiPuncte']] = relationship('TranzactiiPuncte', back_populates='utilizatori')
    urmariri_autori_id_autor_urmarit: Mapped[list['UrmaririAutori']] = relationship('UrmaririAutori', foreign_keys='[UrmaririAutori.id_autor_urmarit]', back_populates='utilizatori')
    urmariri_autori_id_urmaritor: Mapped[list['UrmaririAutori']] = relationship('UrmaririAutori', foreign_keys='[UrmaririAutori.id_urmaritor]', back_populates='utilizatori_')
    biblioteca_utilizator: Mapped[list['BibliotecaUtilizator']] = relationship('BibliotecaUtilizator', back_populates='utilizatori')
    istoric_abonamente: Mapped[list['IstoricAbonamente']] = relationship('IstoricAbonamente', back_populates='utilizatori')
    recenzii: Mapped[list['Recenzii']] = relationship('Recenzii', back_populates='utilizatori')
    venituri_autori: Mapped[list['VenituriAutori']] = relationship('VenituriAutori', back_populates='utilizatori')
    comentarii: Mapped[list['Comentarii']] = relationship('Comentarii', back_populates='utilizatori')
    deblocari_capitole: Mapped[list['DeblocariCapitole']] = relationship('DeblocariCapitole', back_populates='utilizatori')
    progres_lectura: Mapped[list['ProgresLectura']] = relationship('ProgresLectura', back_populates='utilizatori')
    vizualizari_capitole: Mapped[list['VizualizariCapitole']] = relationship('VizualizariCapitole', back_populates='utilizatori')
    sesiuni_acces: Mapped[list['SesiuniAcces']] = relationship('SesiuniAcces', back_populates='utilizatori')
    roluri_asignate: Mapped[list['UtilizatorRol']] = relationship('UtilizatorRol', back_populates='utilizator')
    profil_autor: Mapped[Optional['ProfilAutor']] = relationship(
        'ProfilAutor', foreign_keys='[ProfilAutor.id_utilizator]', back_populates='utilizator', uselist=False,
    )


class Carti(Base):
    __tablename__ = 'carti'
    __table_args__ = (
        ForeignKeyConstraint(['id_autor'], ['utilizatori.id'], ondelete='CASCADE', name='carti_id_autor_fkey'),
        PrimaryKeyConstraint('id', name='carti_pkey'),
        CheckConstraint("stare IN ('ciorna', 'publicat')", name='carti_stare_check'),
        Index('uq_carti_autor_titlu_activ', 'id_autor', text('lower(titlu)'), unique=True, postgresql_where=text('NOT este_sters')),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    titlu: Mapped[str] = mapped_column(String(150), nullable=False)
    id_autor: Mapped[Optional[int]] = mapped_column(Integer)
    descriere: Mapped[Optional[str]] = mapped_column(Text)
    url_imagine_coperta: Mapped[Optional[str]] = mapped_column(String(255))
    stare: Mapped[Optional[str]] = mapped_column(String(20), server_default=text("'ciorna'::character varying"))
    data_crearii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))
    este_sters: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text('false'))

    utilizatori: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', back_populates='carti')
    categorii: Mapped[list['Categorii']] = relationship('Categorii', secondary='categorii_carti', back_populates='carti')
    biblioteca_utilizator: Mapped[list['BibliotecaUtilizator']] = relationship('BibliotecaUtilizator', back_populates='carti')
    capitole: Mapped[list['Capitole']] = relationship('Capitole', back_populates='carti')
    recenzii: Mapped[list['Recenzii']] = relationship('Recenzii', back_populates='carti')
    progres_lectura: Mapped[list['ProgresLectura']] = relationship('ProgresLectura', back_populates='carti')


class RevizieCarte(Base):
    __tablename__ = 'revizii_carti'
    __table_args__ = (
        ForeignKeyConstraint(['id_carte'], ['carti.id'], ondelete='CASCADE', name='revizii_carti_id_carte_fkey'),
        PrimaryKeyConstraint('id_carte', name='revizii_carti_pkey'),
    )

    id_carte: Mapped[int] = mapped_column(Integer, primary_key=True)
    versiune_baza: Mapped[dict] = mapped_column(JSON, nullable=False)
    continut_schita: Mapped[dict] = mapped_column(JSON, nullable=False)
    data_actualizarii: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False, server_default=text('CURRENT_TIMESTAMP'))


class MediaRevizie(Base):
    __tablename__ = 'media_revizii'
    __table_args__ = (
        ForeignKeyConstraint(['id_carte'], ['revizii_carti.id_carte'], ondelete='CASCADE', name='media_revizii_id_carte_fkey'),
        PrimaryKeyConstraint('id_carte', 'capitol_cheie', 'tip', name='media_revizii_pkey'),
        CheckConstraint("tip IN ('epub', 'video')", name='media_revizii_tip_check'),
        CheckConstraint("dimensiune > 0 AND ((tip = 'epub' AND dimensiune <= 20971520) OR (tip = 'video' AND dimensiune <= 52428800))", name='media_revizii_dimensiune_check'),
    )

    id_carte: Mapped[int] = mapped_column(Integer, primary_key=True)
    capitol_cheie: Mapped[str] = mapped_column(String(50), primary_key=True)
    tip: Mapped[str] = mapped_column(String(10), primary_key=True)
    dimensiune: Mapped[int] = mapped_column(Integer, nullable=False)
    date: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, deferred=True)


class EbookRevizie(Base):
    __tablename__ = 'ebookuri_revizii'
    __table_args__ = (
        ForeignKeyConstraint(['id_carte'], ['revizii_carti.id_carte'], ondelete='CASCADE', name='ebookuri_revizii_id_carte_fkey'),
        PrimaryKeyConstraint('id_carte', 'capitol_cheie', name='ebookuri_revizii_pkey'),
        CheckConstraint('dimensiune > 0 AND dimensiune <= 20971520', name='ebookuri_revizii_dimensiune_check'),
    )

    id_carte: Mapped[int] = mapped_column(Integer, primary_key=True)
    capitol_cheie: Mapped[str] = mapped_column(String(50), primary_key=True)
    dimensiune: Mapped[int] = mapped_column(Integer, nullable=False)
    date: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, deferred=True)


class ImagineRevizie(Base):
    __tablename__ = 'imagini_revizii'
    __table_args__ = (
        ForeignKeyConstraint(['id_carte'], ['revizii_carti.id_carte'], ondelete='CASCADE', name='imagini_revizii_id_carte_fkey'),
        PrimaryKeyConstraint('id', name='imagini_revizii_pkey'),
        CheckConstraint("tip_mime IN ('image/png', 'image/jpeg', 'image/webp')", name='imagini_revizii_mime_check'),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_carte: Mapped[int] = mapped_column(Integer, nullable=False)
    capitol_cheie: Mapped[str] = mapped_column(String(50), nullable=False)
    tip_mime: Mapped[str] = mapped_column(String(20), nullable=False)
    date: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, deferred=True)
    text_alternativ: Mapped[str] = mapped_column(String(250), nullable=False, server_default=text("''"))


class CereriRetragere(Base):
    __tablename__ = 'cereri_retragere'
    __table_args__ = (
        CheckConstraint('suma > 0', name='cereri_retragere_suma_pozitiva_check'),
        CheckConstraint("stare IN ('in_asteptare', 'aprobata', 'respinsa', 'expirata')", name='cereri_retragere_stare_check'),
        ForeignKeyConstraint(['id_autor'], ['utilizatori.id'], ondelete='SET NULL', name='cereri_retragere_id_autor_fkey'),
        ForeignKeyConstraint(['id_admin_procesare'], ['utilizatori.id'], ondelete='SET NULL', name='cereri_retragere_id_admin_procesare_fkey'),
        PrimaryKeyConstraint('id', name='cereri_retragere_pkey'),
        Index('ix_cereri_retragere_autor_rezervare', 'id_autor', 'stare', 'expira_la'),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    suma: Mapped[decimal.Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    id_autor: Mapped[Optional[int]] = mapped_column(Integer)
    stare: Mapped[Optional[str]] = mapped_column(String(20), server_default=text("'in_asteptare'::character varying"))
    data_crearii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))
    expira_la: Mapped[datetime.datetime] = mapped_column(
        DateTime(True), nullable=False, server_default=text("CURRENT_TIMESTAMP + INTERVAL '7 days'"),
    )
    data_procesarii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    id_admin_procesare: Mapped[Optional[int]] = mapped_column(Integer)
    observatii_procesare: Mapped[Optional[str]] = mapped_column(Text)

    utilizatori: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', foreign_keys=[id_autor], back_populates='cereri_retragere')
    admin_procesare: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', foreign_keys=[id_admin_procesare], back_populates='cereri_retragere_procesate')


class Notificari(Base):
    __tablename__ = 'notificari'
    __table_args__ = (
        ForeignKeyConstraint(['id_utilizator'], ['utilizatori.id'], ondelete='CASCADE', name='notificari_id_utilizator_fkey'),
        PrimaryKeyConstraint('id', name='notificari_pkey')
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    titlu: Mapped[str] = mapped_column(String(150), nullable=False)
    mesaj: Mapped[str] = mapped_column(Text, nullable=False)
    id_utilizator: Mapped[Optional[int]] = mapped_column(Integer)
    este_citita: Mapped[Optional[bool]] = mapped_column(Boolean, server_default=text('false'))
    data_crearii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))

    utilizatori: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', back_populates='notificari')


class ComandaSimulata(Base):
    __tablename__ = 'comenzi_simulate'
    __table_args__ = (
        ForeignKeyConstraint(['id_utilizator'], ['utilizatori.id'], ondelete='RESTRICT', name='comenzi_simulate_utilizator_fkey'),
        ForeignKeyConstraint(['id_plata'], ['plati.id'], ondelete='RESTRICT', name='comenzi_simulate_plata_fkey'),
        PrimaryKeyConstraint('cheie', name='comenzi_simulate_pkey'),
        CheckConstraint('puncte > 0', name='comenzi_simulate_puncte_check'),
    )

    cheie: Mapped[str] = mapped_column(String(36), primary_key=True)
    id_utilizator: Mapped[int] = mapped_column(Integer, nullable=False)
    id_plata: Mapped[int] = mapped_column(Integer, nullable=False)
    puncte: Mapped[int] = mapped_column(Integer, nullable=False)


class Plati(Base):
    __tablename__ = 'plati'
    __table_args__ = (
        CheckConstraint('suma_reala >= 0', name='plati_suma_pozitiva_check'),
        CheckConstraint("stare IN ('finalizat', 'rambursat')", name='plati_stare_check'),
        ForeignKeyConstraint(['id_utilizator'], ['utilizatori.id'], ondelete='SET NULL', name='plati_id_utilizator_fkey'),
        ForeignKeyConstraint(['id_admin_rambursare'], ['utilizatori.id'], ondelete='SET NULL', name='plati_id_admin_rambursare_fkey'),
        PrimaryKeyConstraint('id', name='plati_pkey')
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    suma_reala: Mapped[decimal.Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    scop_plata: Mapped[str] = mapped_column(String(50), nullable=False)
    id_utilizator: Mapped[Optional[int]] = mapped_column(Integer)
    moneda: Mapped[Optional[str]] = mapped_column(String(3), server_default=text("'RON'::character varying"))
    stare: Mapped[Optional[str]] = mapped_column(String(20), server_default=text("'finalizat'::character varying"))
    data_crearii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))
    id_admin_rambursare: Mapped[Optional[int]] = mapped_column(Integer)
    motiv_rambursare: Mapped[Optional[str]] = mapped_column(Text)
    data_rambursarii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))

    utilizatori: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', foreign_keys=[id_utilizator], back_populates='plati')
    admin_rambursare: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', foreign_keys=[id_admin_rambursare], back_populates='plati_rambursate')
    istoric_abonamente: Mapped[list['IstoricAbonamente']] = relationship('IstoricAbonamente', back_populates='plati')
    venituri_autori: Mapped[list['VenituriAutori']] = relationship('VenituriAutori', back_populates='plati')


class RapoarteContinut(Base):
    __tablename__ = 'rapoarte_continut'
    __table_args__ = (
        ForeignKeyConstraint(['id_admin_rezolvare'], ['utilizatori.id'], ondelete='SET NULL', name='rapoarte_continut_id_admin_rezolvare_fkey'),
        CheckConstraint("stare IN ('deschis', 'rezolvat', 'respins')", name='rapoarte_continut_stare_check'),
        ForeignKeyConstraint(['id_raportor'], ['utilizatori.id'], ondelete='SET NULL', name='rapoarte_continut_id_raportor_fkey'),
        PrimaryKeyConstraint('id', name='rapoarte_continut_pkey')
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tip_tinta: Mapped[str] = mapped_column(String(50), nullable=False)
    id_tinta: Mapped[int] = mapped_column(Integer, nullable=False)
    motiv: Mapped[str] = mapped_column(Text, nullable=False)
    id_raportor: Mapped[Optional[int]] = mapped_column(Integer)
    stare: Mapped[Optional[str]] = mapped_column(String(20), server_default=text("'deschis'::character varying"))
    id_admin_rezolvare: Mapped[Optional[int]] = mapped_column(Integer)
    data_crearii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))
    data_rezolvarii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))

    utilizatori: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', foreign_keys=[id_admin_rezolvare], back_populates='rapoarte_continut_id_admin_rezolvare')
    utilizatori_: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', foreign_keys=[id_raportor], back_populates='rapoarte_continut_id_raportor')


class TranzactiiPuncte(Base):
    __tablename__ = 'tranzactii_puncte'
    __table_args__ = (
        ForeignKeyConstraint(['id_utilizator'], ['utilizatori.id'], ondelete='SET NULL', name='tranzactii_puncte_id_utilizator_fkey'),
        PrimaryKeyConstraint('id', name='tranzactii_puncte_pkey')
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    valoare: Mapped[int] = mapped_column(Integer, nullable=False)
    tip_tranzactie: Mapped[str] = mapped_column(String(10), nullable=False)
    motiv: Mapped[str] = mapped_column(String(100), nullable=False)
    id_utilizator: Mapped[Optional[int]] = mapped_column(Integer)
    tip_referinta: Mapped[Optional[str]] = mapped_column(String(50))
    id_referinta: Mapped[Optional[int]] = mapped_column(Integer)
    data_crearii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))

    utilizatori: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', back_populates='tranzactii_puncte')


class UrmaririAutori(Base):
    __tablename__ = 'urmariri_autori'
    __table_args__ = (
        ForeignKeyConstraint(['id_autor_urmarit'], ['utilizatori.id'], ondelete='CASCADE', name='urmariri_autori_id_autor_urmarit_fkey'),
        ForeignKeyConstraint(['id_urmaritor'], ['utilizatori.id'], ondelete='CASCADE', name='urmariri_autori_id_urmaritor_fkey'),
        PrimaryKeyConstraint('id_urmaritor', 'id_autor_urmarit', name='urmariri_autori_pkey')
    )

    id_urmaritor: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_autor_urmarit: Mapped[int] = mapped_column(Integer, primary_key=True)
    data_crearii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))

    utilizatori: Mapped['Utilizatori'] = relationship('Utilizatori', foreign_keys=[id_autor_urmarit], back_populates='urmariri_autori_id_autor_urmarit')
    utilizatori_: Mapped['Utilizatori'] = relationship('Utilizatori', foreign_keys=[id_urmaritor], back_populates='urmariri_autori_id_urmaritor')


class BibliotecaUtilizator(Base):
    __tablename__ = 'biblioteca_utilizator'
    __table_args__ = (
        ForeignKeyConstraint(['id_carte'], ['carti.id'], ondelete='CASCADE', name='biblioteca_utilizator_id_carte_fkey'),
        ForeignKeyConstraint(['id_utilizator'], ['utilizatori.id'], ondelete='CASCADE', name='biblioteca_utilizator_id_utilizator_fkey'),
        PrimaryKeyConstraint('id_utilizator', 'id_carte', name='biblioteca_utilizator_pkey')
    )

    id_utilizator: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_carte: Mapped[int] = mapped_column(Integer, primary_key=True)
    data_adaugarii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))

    carti: Mapped['Carti'] = relationship('Carti', back_populates='biblioteca_utilizator')
    utilizatori: Mapped['Utilizatori'] = relationship('Utilizatori', back_populates='biblioteca_utilizator')


class Capitole(Base):
    __tablename__ = 'capitole'
    __table_args__ = (
        CheckConstraint('numar_capitol >= 1', name='capitole_numar_pozitiv_check'),
        CheckConstraint('cost_puncte >= 0', name='capitole_cost_pozitiv_check'),
        CheckConstraint("stare IN ('ciorna', 'publicat')", name='capitole_stare_check'),
        CheckConstraint("format_continut IN ('text', 'markdown')", name='capitole_format_continut_check'),
        ForeignKeyConstraint(['id_carte'], ['carti.id'], ondelete='CASCADE', name='capitole_id_carte_fkey'),
        PrimaryKeyConstraint('id', name='capitole_pkey'),
        Index('uq_capitole_carte_numar_activ', 'id_carte', 'numar_capitol', unique=True, postgresql_where=text('NOT este_sters')),
        Index('uq_capitole_carte_titlu_activ', 'id_carte', text('lower(titlu)'), unique=True, postgresql_where=text('NOT este_sters')),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    numar_capitol: Mapped[int] = mapped_column(Integer, nullable=False)
    titlu: Mapped[str] = mapped_column(String(150), nullable=False)
    continut: Mapped[str] = mapped_column(Text, nullable=False)
    format_continut: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'text'"))
    id_carte: Mapped[Optional[int]] = mapped_column(Integer)
    este_gratuit: Mapped[Optional[bool]] = mapped_column(Boolean, server_default=text('false'))
    cost_puncte: Mapped[Optional[int]] = mapped_column(Integer, server_default=text('0'))
    stare: Mapped[Optional[str]] = mapped_column(String(20), server_default=text("'ciorna'::character varying"))
    data_crearii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))
    este_sters: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text('false'))

    carti: Mapped[Optional['Carti']] = relationship('Carti', back_populates='capitole')
    comentarii: Mapped[list['Comentarii']] = relationship('Comentarii', back_populates='capitole')
    deblocari_capitole: Mapped[list['DeblocariCapitole']] = relationship('DeblocariCapitole', back_populates='capitole')
    progres_lectura: Mapped[list['ProgresLectura']] = relationship('ProgresLectura', back_populates='capitole')
    vizualizari_capitole: Mapped[list['VizualizariCapitole']] = relationship('VizualizariCapitole', back_populates='capitole')


t_categorii_carti = Table(
    'categorii_carti', Base.metadata,
    Column('id_carte', Integer, primary_key=True),
    Column('id_categorie', Integer, primary_key=True),
    ForeignKeyConstraint(['id_carte'], ['carti.id'], ondelete='CASCADE', name='categorii_carti_id_carte_fkey'),
    ForeignKeyConstraint(['id_categorie'], ['categorii.id'], ondelete='CASCADE', name='categorii_carti_id_categorie_fkey'),
    PrimaryKeyConstraint('id_carte', 'id_categorie', name='categorii_carti_pkey')
)


class ImaginiCapitol(Base):
    __tablename__ = 'imagini_capitol'
    __table_args__ = (
        ForeignKeyConstraint(['id_capitol'], ['capitole.id'], ondelete='CASCADE', name='imagini_capitol_id_capitol_fkey'),
        PrimaryKeyConstraint('id', name='imagini_capitol_pkey'),
        UniqueConstraint('id_capitol', 'pozitie', name='imagini_capitol_pozitie_key'),
        CheckConstraint('pozitie > 0', name='imagini_capitol_pozitie_check'),
        CheckConstraint("tip_mime IN ('image/png', 'image/jpeg', 'image/webp')", name='imagini_capitol_mime_check'),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_capitol: Mapped[int] = mapped_column(Integer, nullable=False)
    pozitie: Mapped[int] = mapped_column(Integer, nullable=False)
    tip_mime: Mapped[str] = mapped_column(String(20), nullable=False)
    date: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, deferred=True)
    text_alternativ: Mapped[str] = mapped_column(String(250), nullable=False, server_default=text("''"))


class EpubCapitol(Base):
    __tablename__ = 'epub_capitole'
    __table_args__ = (
        ForeignKeyConstraint(['id_capitol'], ['capitole.id'], ondelete='CASCADE', name='epub_capitole_id_capitol_fkey'),
        PrimaryKeyConstraint('id_capitol', name='epub_capitole_pkey'),
        CheckConstraint('dimensiune > 0 AND dimensiune <= 20971520', name='epub_capitole_dimensiune_check'),
    )

    id_capitol: Mapped[int] = mapped_column(Integer, primary_key=True)
    dimensiune: Mapped[int] = mapped_column(Integer, nullable=False)
    date: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, deferred=True)


class VideoCapitol(Base):
    __tablename__ = 'video_capitole'
    __table_args__ = (
        ForeignKeyConstraint(['id_capitol'], ['capitole.id'], ondelete='CASCADE', name='video_capitole_id_capitol_fkey'),
        PrimaryKeyConstraint('id_capitol', name='video_capitole_pkey'),
        CheckConstraint('dimensiune > 0 AND dimensiune <= 52428800', name='video_capitole_dimensiune_check'),
    )

    id_capitol: Mapped[int] = mapped_column(Integer, primary_key=True)
    dimensiune: Mapped[int] = mapped_column(Integer, nullable=False)
    date: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, deferred=True)


class EbookCapitol(Base):
    __tablename__ = 'ebookuri_capitole'
    __table_args__ = (
        ForeignKeyConstraint(['id_capitol'], ['capitole.id'], ondelete='CASCADE', name='ebookuri_capitole_id_capitol_fkey'),
        PrimaryKeyConstraint('id_capitol', name='ebookuri_capitole_pkey'),
        CheckConstraint('dimensiune > 0 AND dimensiune <= 20971520', name='ebookuri_capitole_dimensiune_check'),
    )

    id_capitol: Mapped[int] = mapped_column(Integer, primary_key=True)
    dimensiune: Mapped[int] = mapped_column(Integer, nullable=False)
    date: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, deferred=True)


class IstoricAbonamente(Base):
    __tablename__ = 'istoric_abonamente'
    __table_args__ = (
        ForeignKeyConstraint(['id_nivel'], ['nivele_abonament.id'], ondelete='SET NULL', name='istoric_abonamente_id_nivel_fkey'),
        CheckConstraint('data_sfarsit > data_inceput', name='istoric_abonamente_interval_valid_check'),
        CheckConstraint("stare IN ('activ', 'anulat', 'expirat')", name='istoric_abonamente_stare_check'),
        ForeignKeyConstraint(['id_plata'], ['plati.id'], ondelete='SET NULL', name='istoric_abonamente_id_plata_fkey'),
        ForeignKeyConstraint(['id_utilizator'], ['utilizatori.id'], ondelete='SET NULL', name='istoric_abonamente_id_utilizator_fkey'),
        PrimaryKeyConstraint('id', name='istoric_abonamente_pkey'),
        Index('uq_istoric_abonamente_utilizator_activ', 'id_utilizator', unique=True, postgresql_where=text("stare = 'activ'")),
        UniqueConstraint('cheie_comanda', name='uq_istoric_abonamente_cheie_comanda'),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    data_inceput: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False)
    data_sfarsit: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False)
    id_utilizator: Mapped[Optional[int]] = mapped_column(Integer)
    id_nivel: Mapped[Optional[int]] = mapped_column(Integer)
    id_plata: Mapped[Optional[int]] = mapped_column(Integer)
    cheie_comanda: Mapped[Optional[str]] = mapped_column(String(36))
    stare: Mapped[Optional[str]] = mapped_column(String(20), server_default=text("'activ'::character varying"))

    nivele_abonament: Mapped[Optional['NiveleAbonament']] = relationship('NiveleAbonament', back_populates='istoric_abonamente')
    plati: Mapped[Optional['Plati']] = relationship('Plati', back_populates='istoric_abonamente')
    utilizatori: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', back_populates='istoric_abonamente')


class Recenzii(Base):
    __tablename__ = 'recenzii'
    __table_args__ = (
        CheckConstraint('nota >= 1 AND nota <= 5', name='recenzii_nota_check'),
        ForeignKeyConstraint(['id_carte'], ['carti.id'], ondelete='CASCADE', name='recenzii_id_carte_fkey'),
        ForeignKeyConstraint(['id_utilizator'], ['utilizatori.id'], ondelete='CASCADE', name='recenzii_id_utilizator_fkey'),
        PrimaryKeyConstraint('id', name='recenzii_pkey'),
        UniqueConstraint('id_utilizator', 'id_carte', name='unique_user_review')
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_utilizator: Mapped[Optional[int]] = mapped_column(Integer)
    id_carte: Mapped[Optional[int]] = mapped_column(Integer)
    nota: Mapped[Optional[int]] = mapped_column(Integer)
    text_comentariu: Mapped[Optional[str]] = mapped_column(Text)
    data_crearii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))
    este_sters: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text('false'))

    carti: Mapped[Optional['Carti']] = relationship('Carti', back_populates='recenzii')
    utilizatori: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', back_populates='recenzii')


class VenituriAutori(Base):
    __tablename__ = 'venituri_autori'
    __table_args__ = (
        CheckConstraint('suma_castigata >= 0', name='venituri_autori_suma_non_negativa_check'),
        CheckConstraint('comision_platforma >= 0', name='venituri_autori_comision_non_negativ_check'),
        ForeignKeyConstraint(['id_autor'], ['utilizatori.id'], ondelete='SET NULL', name='venituri_autori_id_autor_fkey'),
        ForeignKeyConstraint(['id_plata_sursa'], ['plati.id'], ondelete='SET NULL', name='venituri_autori_id_plata_sursa_fkey'),
        ForeignKeyConstraint(['id_tranzactie_puncte'], ['tranzactii_puncte.id'], ondelete='RESTRICT', name='venituri_autori_tranzactie_puncte_fkey'),
        PrimaryKeyConstraint('id', name='venituri_autori_pkey'),
        UniqueConstraint('id_tranzactie_puncte', name='uq_venituri_autori_tranzactie_puncte'),
        Index('ix_venituri_autori_disponibilitate', 'id_autor', 'este_anulat', 'devine_disponibil_la'),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    suma_castigata: Mapped[decimal.Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    comision_platforma: Mapped[decimal.Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    id_autor: Mapped[Optional[int]] = mapped_column(Integer)
    id_plata_sursa: Mapped[Optional[int]] = mapped_column(Integer)
    id_tranzactie_puncte: Mapped[Optional[int]] = mapped_column(Integer)
    data_crearii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))
    devine_disponibil_la: Mapped[datetime.datetime] = mapped_column(
        DateTime(True), nullable=False, server_default=text("CURRENT_TIMESTAMP + INTERVAL '30 days'"),
    )
    este_anulat: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text('false'))
    data_anularii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))

    utilizatori: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', back_populates='venituri_autori')
    plati: Mapped[Optional['Plati']] = relationship('Plati', back_populates='venituri_autori')


class Comentarii(Base):
    __tablename__ = 'comentarii'
    __table_args__ = (
        ForeignKeyConstraint(['id_capitol'], ['capitole.id'], ondelete='CASCADE', name='comentarii_id_capitol_fkey'),
        ForeignKeyConstraint(['id_utilizator'], ['utilizatori.id'], ondelete='CASCADE', name='comentarii_id_utilizator_fkey'),
        PrimaryKeyConstraint('id', name='comentarii_pkey')
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    continut: Mapped[str] = mapped_column(Text, nullable=False)
    id_capitol: Mapped[Optional[int]] = mapped_column(Integer)
    id_utilizator: Mapped[Optional[int]] = mapped_column(Integer)
    data_crearii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))
    este_sters: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text('false'))

    capitole: Mapped[Optional['Capitole']] = relationship('Capitole', back_populates='comentarii')
    utilizatori: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', back_populates='comentarii')


class RambursareCapitol(Base):
    __tablename__ = 'rambursari_capitole'
    __table_args__ = (
        ForeignKeyConstraint(['id_tranzactie'], ['tranzactii_puncte.id'], ondelete='RESTRICT', name='rambursari_capitole_tranzactie_fkey'),
        PrimaryKeyConstraint('id_tranzactie', name='rambursari_capitole_pkey'),
    )
    id_tranzactie: Mapped[int] = mapped_column(Integer, primary_key=True)
    data_rambursarii: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False, server_default=text('CURRENT_TIMESTAMP'))


class DeblocariCapitole(Base):
    __tablename__ = 'deblocari_capitole'
    __table_args__ = (
        ForeignKeyConstraint(['id_capitol'], ['capitole.id'], ondelete='CASCADE', name='deblocari_capitole_id_capitol_fkey'),
        ForeignKeyConstraint(['id_utilizator'], ['utilizatori.id'], ondelete='CASCADE', name='deblocari_capitole_id_utilizator_fkey'),
        PrimaryKeyConstraint('id', name='deblocari_capitole_pkey'),
        UniqueConstraint('id_utilizator', 'id_capitol', name='unique_user_chapter_unlock')
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_utilizator: Mapped[Optional[int]] = mapped_column(Integer)
    id_capitol: Mapped[Optional[int]] = mapped_column(Integer)
    data_deblocarii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))

    capitole: Mapped[Optional['Capitole']] = relationship('Capitole', back_populates='deblocari_capitole')
    utilizatori: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', back_populates='deblocari_capitole')


class ProgresLectura(Base):
    __tablename__ = 'progres_lectura'
    __table_args__ = (
        ForeignKeyConstraint(['id_carte'], ['carti.id'], ondelete='CASCADE', name='progres_lectura_id_carte_fkey'),
        ForeignKeyConstraint(['id_ultimul_capitol_citit'], ['capitole.id'], ondelete='CASCADE', name='progres_lectura_id_ultimul_capitol_citit_fkey'),
        ForeignKeyConstraint(['id_utilizator'], ['utilizatori.id'], ondelete='CASCADE', name='progres_lectura_id_utilizator_fkey'),
        PrimaryKeyConstraint('id', name='progres_lectura_pkey'),
        UniqueConstraint('id_utilizator', 'id_carte', name='unique_user_book')
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_utilizator: Mapped[Optional[int]] = mapped_column(Integer)
    id_carte: Mapped[Optional[int]] = mapped_column(Integer)
    id_ultimul_capitol_citit: Mapped[Optional[int]] = mapped_column(Integer)
    data_actualizarii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))

    carti: Mapped[Optional['Carti']] = relationship('Carti', back_populates='progres_lectura')
    capitole: Mapped[Optional['Capitole']] = relationship('Capitole', back_populates='progres_lectura')
    utilizatori: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', back_populates='progres_lectura')


class SesiuniAcces(Base):
    """Sesiune tehnică pentru un guest sau un utilizator autentificat, fără conturi fictive."""
    __tablename__ = 'sesiuni_acces'
    __table_args__ = (
        CheckConstraint('expira_la IS NULL OR expira_la > data_crearii', name='sesiuni_acces_expirare_check'),
        ForeignKeyConstraint(['id_utilizator'], ['utilizatori.id'], ondelete='SET NULL', name='sesiuni_acces_id_utilizator_fkey'),
        PrimaryKeyConstraint('id', name='sesiuni_acces_pkey'),
        UniqueConstraint('token_hash', name='sesiuni_acces_token_hash_key'),
        Index('ix_sesiuni_acces_utilizator_activitate', 'id_utilizator', 'data_ultima_activitate'),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    id_utilizator: Mapped[Optional[int]] = mapped_column(Integer)
    data_crearii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))
    data_ultima_activitate: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))
    expira_la: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    revocata_la: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))

    utilizatori: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', back_populates='sesiuni_acces')
    vizualizari_capitole: Mapped[list['VizualizariCapitole']] = relationship('VizualizariCapitole', back_populates='sesiuni_acces')


class VizualizariCapitole(Base):
    __tablename__ = 'vizualizari_capitole'
    __table_args__ = (
        ForeignKeyConstraint(['id_capitol'], ['capitole.id'], ondelete='CASCADE', name='vizualizari_capitole_id_capitol_fkey'),
        ForeignKeyConstraint(['id_sesiune_acces'], ['sesiuni_acces.id'], ondelete='SET NULL', name='vizualizari_capitole_id_sesiune_acces_fkey'),
        ForeignKeyConstraint(['id_utilizator'], ['utilizatori.id'], ondelete='CASCADE', name='vizualizari_capitole_id_utilizator_fkey'),
        PrimaryKeyConstraint('id', name='vizualizari_capitole_pkey')
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_capitol: Mapped[Optional[int]] = mapped_column(Integer)
    id_utilizator: Mapped[Optional[int]] = mapped_column(Integer)
    id_sesiune_acces: Mapped[Optional[int]] = mapped_column(Integer)
    data_vizualizarii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))

    capitole: Mapped[Optional['Capitole']] = relationship('Capitole', back_populates='vizualizari_capitole')
    utilizatori: Mapped[Optional['Utilizatori']] = relationship('Utilizatori', back_populates='vizualizari_capitole')
    sesiuni_acces: Mapped[Optional['SesiuniAcces']] = relationship('SesiuniAcces', back_populates='vizualizari_capitole')

class AlerteSistem(Base):
    __tablename__ = 'alerte_sistem'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='alerte_sistem_pkey'),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mesaj: Mapped[str] = mapped_column(String(255), nullable=False)
    tip_alerta: Mapped[Optional[str]] = mapped_column(String(50), server_default=text("'info'::character varying"))
    data_crearii: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True), server_default=text('CURRENT_TIMESTAMP'))
