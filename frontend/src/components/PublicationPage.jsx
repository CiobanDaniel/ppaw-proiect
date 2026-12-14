import ErrorNotice from '../ErrorNotice'

export default function PublicationPage({ book, error, message, busy, t, onLibrary, onRead, onUnlock, onRefund, onBack }) {
  return <main className="detail-shell">
    <button className="back-link" type="button" onClick={onBack}>← {t('backCatalog')}</button>
    <ErrorNotice message={error} className="notice error" />
    {message && <p className="notice" role="status">{t(message)}</p>}
    <section className="book-detail" aria-labelledby="publication-title">
      <div className="book-cover large-cover" aria-hidden="true">{book.url_imagine_coperta ? <img src={book.url_imagine_coperta} alt="" /> : book.titlu.slice(0, 2).toUpperCase()}</div>
      <div>
        <p className="eyebrow">{book.autor || t('author')}</p>
        <h1 id="publication-title">{book.titlu}</h1>
        <p className="description">{book.descriere || t('pending')}</p>
        <button type="button" disabled={busy} onClick={onLibrary}>{t('libraryAdd')}</button>
        {book.categorii.length > 0 && <div className="tags">{book.categorii.map((category) => <span key={category}>{category}</span>)}</div>}
      </div>
    </section>
    <section className="chapters" aria-labelledby="chapters-title">
      <h2 id="chapters-title">{t('chapters')}</h2>
      {book.capitole.length === 0 ? <p>{t('noChapters')}</p> : <ol>{book.capitole.map((chapter) => <li key={chapter.id}>
        <div><strong>{chapter.numar_capitol}. {chapter.titlu}</strong><small>{chapter.este_gratuit ? t('guest') : `${t('paidChapter')} · ${chapter.cost_puncte} ${t('points')}`}</small></div>
        <div className="chapter-actions"><button className="primary-button" type="button" disabled={busy} onClick={() => onRead(chapter.id)} aria-label={`${t('read')}: ${chapter.titlu}`}>{t('read')}</button>
          {!chapter.este_gratuit && <><button type="button" disabled={busy} onClick={() => onUnlock(chapter)} aria-label={`${t('unlock')}: ${chapter.titlu}`}>{t('unlock')}</button><button type="button" disabled={busy} onClick={() => onRefund(chapter)} aria-label={`${t('refund')}: ${chapter.titlu}`}>{t('refund')}</button></>}
        </div>
      </li>)}</ol>}
      {busy && <p role="status">{t('processing')}</p>}
    </section>
  </main>
}
