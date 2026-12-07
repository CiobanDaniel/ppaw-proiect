import { useEffect, useState } from 'react'
import DraftEditor from './DraftEditor'
import RevisionEditor from './RevisionEditor'

async function requestStudio(options = {}) {
  const response = await fetch('/api/studio/carti', {
    credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, ...options,
  })
  const data = await response.json().catch(() => null)
  if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : 'Operația nu a putut fi finalizată.')
  return data
}

export default function CreatorStudio() {
  const [books, setBooks] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [selected, setSelected] = useState(null)

  useEffect(() => {
    let active = true
    requestStudio().then((items) => { if (active) setBooks(items) })
      .catch((err) => { if (active) setError(err.message) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  async function createDraft(event) {
    event.preventDefault()
    const form = event.currentTarget
    const values = Object.fromEntries(new FormData(form))
    setError('')
    setMessage('')
    setBusy(true)
    try {
      const book = await requestStudio({ method: 'POST', body: JSON.stringify(values) })
      setBooks((previous) => [book, ...previous])
      form.reset()
      setMessage('Schița a fost salvată și nu este publică.')
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  return <section className="creator-studio" aria-labelledby="studio-title">
    <h2 id="studio-title">Studioul meu</h2>
    <p>Creează o schiță pentru următoarea ta carte. Ea rămâne privată.</p>
    {error && <p role="alert">{error}</p>}
    {message && <p role="status">{message}</p>}
    <form className="account-form" onSubmit={createDraft}>
      <label>Titlu<input name="titlu" maxLength="150" required /></label>
      <label>Descriere<textarea name="descriere" maxLength="5000" rows="3" /></label>
      <button className="primary-button" type="submit" disabled={busy}>{busy ? 'Se salvează…' : 'Creează schița'}</button>
    </form>
    <h3>Lucrările mele</h3>
    {loading ? <p>Se încarcă…</p> : books.length ? <ul>{books.map((book) => <li key={book.id}><strong>{book.titlu}</strong> — {book.stare === 'ciorna' ? 'Schiță' : 'Publicată'} <button type="button" onClick={() => setSelected(book)}>{book.stare === 'ciorna' ? 'Editează' : 'Creează sau continuă revizia'}</button></li>)}</ul> : <p>Nu ai încă lucrări.</p>}
    {selected?.stare === 'ciorna' && <DraftEditor key={selected.id} book={selected} onClose={() => setSelected(null)} onSaved={(updated) => {
      setSelected(updated)
      setBooks((previous) => previous.map((item) => item.id === updated.id ? updated : item))
    }} />}
    {selected?.stare === 'publicat' && <RevisionEditor key={selected.id} book={selected} onClose={() => setSelected(null)} onPublished={(updated) => setBooks((previous) => previous.map((item) => item.id === updated.id ? updated : item))} />}
  </section>
}
