import { useEffect, useState } from 'react'
import ChapterTextEditor from './ChapterTextEditor'
import ChapterImages from './ChapterImages'
import ChapterEbook from './ChapterEbook'
import ChapterVideo from './ChapterVideo'
import ChapterEpub from './ChapterEpub'

async function request(path, options = {}) {
  const response = await fetch(`/api/studio/carti/${path}`, {
    credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, ...options,
  })
  const data = await response.json().catch(() => null)
  if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : 'Operația nu a putut fi finalizată.')
  return data
}

export default function DraftEditor({ book, onClose, onSaved }) {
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
      setMessage('Schița a fost actualizată.')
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
      setMessage('Capitolul a fost salvat ca schiță.')
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  async function publishBook() {
    if (!window.confirm('Publici cartea și toate capitolele ei active? Capitolele noi din studio sunt gratuite; cele existente își păstrează setările de acces.')) return
    setError(''); setMessage(''); setBusy(true)
    try {
      const updated = await request(`${book.id}/publicare`, { method: 'POST', body: '{}' })
      onSaved(updated)
      onClose()
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  return <section className="draft-editor" aria-label="Editare schiță">
    <h3>Editează schița</h3>
    {error && <p role="alert">{error}</p>}{message && <p role="status">{message}</p>}
    <form className="account-form" onSubmit={saveBook}>
      <label>Titlu<input name="titlu" defaultValue={book.titlu} maxLength="150" required /></label>
      <label>Descriere<textarea name="descriere" defaultValue={book.descriere || ''} maxLength="5000" rows="3" /></label>
      <button className="primary-button" disabled={busy}>Salvează cartea</button>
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
    <h3>Capitole</h3>
    {chapters.length ? <ul>{chapters.map((item) => <li key={item.id}>{item.numar}. {item.titlu} — {item.stare === 'ciorna' ? <button type="button" onClick={() => setChapter(item)}>Editează</button> : 'Publicat'}</li>)}</ul> : <p>Nu există capitole.</p>}
    <form key={`${chapter?.id || 'new'}-${chapterFormVersion}`} className="account-form" onSubmit={saveChapter}>
      <h4>{chapter ? 'Editează capitolul' : 'Capitol nou'}</h4>
      <label>Număr<input name="numar" type="number" min="1" max="2147483647" defaultValue={chapter?.numar || 1} required /></label>
      <label>Titlu<input name="titlu" defaultValue={chapter?.titlu || ''} maxLength="150" required /></label>
      <ChapterTextEditor chapter={chapter} />
      <button className="primary-button" disabled={busy}>Salvează capitolul</button>
      {chapter && <button type="button" onClick={() => setChapter(null)}>Anulează editarea</button>}
    </form>
    <p>La publicare, toate capitolele active devin vizibile. Capitolele noi din studio sunt gratuite; cele existente își păstrează setările de acces. Salvează modificările înainte de publicare.</p>
    <button className="primary-button" type="button" disabled={busy} onClick={publishBook}>Publică această carte</button>
    <button type="button" onClick={onClose}>Închide editorul</button>
  </section>
}
