import ChapterContent from './ChapterContent'
import EpubReader from './EpubReader'
import ChapterComments from './ChapterComments'
import ErrorNotice from '../ErrorNotice'

export default function ReaderPage({ chapter, book, error, busy, previous, next, onRead, onBack, t }) {
  return <main className="reader-shell">
    <button className="back-link" type="button" onClick={onBack}>← {t('backBook')}</button>
    <article className="reader">
      {book && <p className="reader-book-title">{book.titlu}</p>}
      <p className="eyebrow">{t('chapter')} {chapter.numar_capitol}</p>
      <h1>{chapter.titlu}</h1>
      <ErrorNotice message={error} className="notice error" />
      {busy && <p role="status">{t('loadingChapter')}</p>}
      <ChapterContent content={chapter.continut} format={chapter.format_continut} images={chapter.imagini || []} />
      {chapter.are_ebook && <p><a href={`/api/ebookuri/capitol/${chapter.id}?vizualizare=true`} target="_blank" rel="noopener noreferrer">{t('viewPdf')}</a> · <a href={`/api/ebookuri/capitol/${chapter.id}`}>{t('downloadPdf')}</a></p>}
      {chapter.are_video && <video controls preload="metadata" aria-label={`${t('chapterVideo')}: ${chapter.titlu}`} style={{ maxWidth: '100%' }} src={`/api/video/capitol/${chapter.id}`} />}
      {chapter.are_epub && <><p><a href={`/api/epub/capitol/${chapter.id}`}>{t('downloadEpub')}</a></p><EpubReader key={chapter.id} chapterId={chapter.id} t={t} /></>}
      <nav className="reader-chapter-nav" aria-label={t('chapterNavigation')}>
        <button type="button" disabled={!previous || busy} onClick={() => onRead(previous.id)}>← {t('previousChapter')}</button>
        <button type="button" disabled={!next || busy} onClick={() => onRead(next.id)}>{t('nextChapter')} →</button>
      </nav>
      <ChapterComments key={chapter.id} chapterId={chapter.id} t={t} />
    </article>
  </main>
}
