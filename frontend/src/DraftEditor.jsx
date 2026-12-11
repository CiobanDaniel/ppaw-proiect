import { useEffect, useState } from 'react'
import ChapterTextEditor from './studio/ChapterTextEditor'
import ChapterImages from './studio/ChapterImages'
import ChapterEbook from './studio/ChapterEbook'
import ChapterVideo from './studio/ChapterVideo'
import ChapterEpub from './studio/ChapterEpub'
import { useText } from './languageContext'
import ErrorNotice from './ErrorNotice'

async function request(path, options = {}) {
  const response = await fetch(`/api/studio/carti/${path}`, {
    credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, ...options,
  })
  const data = await response.json().catch(() => null)
  if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : 'Operația nu a putut fi finalizată.')
  return data
}

export default function DraftEditor({ book, onClose, onSaved }) {
  const text = useText()
  const [chapters, setChapters] = useState([])
  const [chapter, setChapter] = useState(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const [chapterFormVersion, setChapterFormVersion] = useState(0)

  useEffect(() => {
    let active = true
    request(`${book.id}/capitole`).then((items) => { if (active) setChapters(items) })
      .catch((err) => { if (active) setError(err.message) })
    return () => { active = false }
  }, [book.id])

  async function saveBook(event) {
    event.preventDefault()
    setError(''); setMessage(''); setBusy(true)
    try {
      const updated = await request(`${book.id}`, { method: 'POST', body: JSON.stringify(Object.fromEntries(new FormData(event.currentTarget))) })
      onSaved(updated)
      setMessage(['Schița a fost actualizată.', 'The draft was updated.'])
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  async function saveChapter(event) {
    event.preventDefault()
    const form = event.currentTarget
    const values = Object.fromEntries(new FormData(form))
    values.numar = Number(values.numar)
    setError(''); setMessage(''); setBusy(true)
    try {
      const suffix = chapter ? `/${chapter.id}` : ''
      const saved = await request(`${book.id}/capitole${suffix}`, { method: 'POST', body: JSON.stringify(values) })
      const current = { ...saved, imagini: chapter?.imagini || [], ebook: chapter?.ebook || null, video: chapter?.video || null, epub: chapter?.epub || null }
      setChapters((previous) => [...previous.filter((item) => item.id !== saved.id), current].sort((a, b) => a.numar - b.numar))
      setChapter(current)
      setChapterFormVersion((version) => version + 1)
      setMessage(['Capitolul a fost salvat ca schiță.', 'The chapter was saved as a draft.'])
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  async function publishBook() {
    if (!window.confirm(text('Publici cartea și toate capitolele ei active? Capitolele noi din studio sunt gratuite; cele existente își păstrează setările de acces.', 'Publish this book and all its active chapters? New studio chapters are free; existing chapters keep their access settings.'))) return
    setError(''); setMessage(''); setBusy(true)
    try {
      const updated = await request(`${book.id}/publicare`, { method: 'POST', body: '{}' })
      onSaved(updated)
      onClose()
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  return <section className="draft-editor" aria-label={text('Editare schiță', 'Edit draft')}>
    <h3>{text('Editează schița', 'Edit draft')}</h3>
    <ErrorNotice message={error} />{message && <p role="status">{text(...message)}</p>}
    <form className="account-form" onSubmit={saveBook}>
      <label>{text('Titlu', 'Title')}<input name="titlu" defaultValue={book.titlu} maxLength="150" required /></label>
      <label>{text('Descriere', 'Description')}<textarea name="descriere" defaultValue={book.descriere || ''} maxLength="5000" rows="3" /></label>
      <button className="primary-button" disabled={busy}>{text('Salvează cartea', 'Save publication')}</button>
    </form>
    {chapter && <ChapterImages chapter={chapter} onAdded={(image) => {
      const updated = { ...chapter, imagini: [...(chapter.imagini || []), image] }
      setChapter(updated)
      setChapters((previous) => previous.map((item) => item.id === updated.id ? updated : item))
    }} onChanged={(images) => {
      const updated = { ...chapter, imagini: images }
      setChapter(updated)
      setChapters((previous) => previous.map((item) => item.id === updated.id ? updated : item))
    }} />}
    {chapter && <ChapterEbook key={chapter.id} chapter={chapter} onChanged={(ebook) => {
      const updated = { ...chapter, ebook }
      setChapter(updated)
      setChapters((previous) => previous.map((item) => item.id === updated.id ? updated : item))
    }} />}
    {chapter && <ChapterVideo key={chapter.id} chapter={chapter} onChanged={(video) => {
      const updated = { ...chapter, video }
      setChapter(updated)
      setChapters((previous) => previous.map((item) => item.id === updated.id ? updated : item))
    }} />}
    {chapter && <ChapterEpub key={chapter.id} chapter={chapter} onChanged={(epub) => {
      const updated = { ...chapter, epub }
      setChapter(updated)
      setChapters((previous) => previous.map((item) => item.id === updated.id ? updated : item))
    }} />}
    <h3>{text('Capitole', 'Chapters')}</h3>
    {chapters.length ? <ul>{chapters.map((item) => <li key={item.id}>{item.numar}. {item.titlu} — {item.stare === 'ciorna' ? <button type="button" onClick={() => setChapter(item)}>{text('Editează', 'Edit')}</button> : text('Publicat', 'Published')}</li>)}</ul> : <p>{text('Nu există capitole.', 'There are no chapters.')}</p>}
    <form key={`${chapter?.id || 'new'}-${chapterFormVersion}`} className="account-form" onSubmit={saveChapter}>
      <h4>{chapter ? text('Editează capitolul', 'Edit chapter') : text('Capitol nou', 'New chapter')}</h4>
      <label>{text('Număr', 'Number')}<input name="numar" type="number" min="1" max="2147483647" defaultValue={chapter?.numar || 1} required /></label>
      <label>{text('Titlu', 'Title')}<input name="titlu" defaultValue={chapter?.titlu || ''} maxLength="150" required /></label>
      <ChapterTextEditor chapter={chapter} />
      <button className="primary-button" disabled={busy}>{text('Salvează capitolul', 'Save chapter')}</button>
      {chapter && <button type="button" onClick={() => setChapter(null)}>{text('Anulează editarea', 'Cancel editing')}</button>}
    </form>
    <p>{text('La publicare, toate capitolele active devin vizibile. Capitolele noi din studio sunt gratuite; cele existente își păstrează setările de acces. Salvează modificările înainte de publicare.', 'Publishing makes all active chapters visible. New studio chapters are free; existing chapters keep their access settings. Save changes before publishing.')}</p>
    <button className="primary-button" type="button" disabled={busy} onClick={publishBook}>{text('Publică această carte', 'Publish this book')}</button>
    <button type="button" onClick={onClose}>{text('Înapoi la studio', 'Back to studio')}</button>
  </section>
}
