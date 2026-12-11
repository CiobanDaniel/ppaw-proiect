from sqlalchemy import CheckConstraint, ForeignKeyConstraint, Integer, LargeBinary, PrimaryKeyConstraint, String, text
from sqlalchemy.orm import Mapped, mapped_column

try:
    from ..models import Base
except ImportError:
    from models import Base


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


