import { useEffect, useState } from 'react'
import DraftEditor from './studio/DraftEditor'
import RevisionEditor from './studio/RevisionEditor'
import { useText } from './languageContext'
import ErrorNotice from './ErrorNotice'

async function requestStudio(options = {}) {
  const response = await fetch('/api/studio/carti', {
    credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, ...options,
  })
  const data = await response.json().catch(() => null)
  if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : 'Operația nu a putut fi finalizată.')
  return data
}

export default function CreatorStudio({ page, navigate }) {
  const text = useText()
  const [books, setBooks] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const selectedId = /^\/studio\/(\d+)$/.exec(page)?.[1]
  const selected = books.find((book) => String(book.id) === selectedId)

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
      setMessage(['Schița a fost salvată și nu este publică.', 'Your draft was saved and remains private.'])
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  if (selected) return <section className="creator-studio" aria-label={text('Editare lucrare', 'Edit publication')}>
    {selected.stare === 'ciorna' ? <DraftEditor key={selected.id} book={selected} onClose={() => navigate('/studio')} onSaved={(updated) => setBooks((previous) => previous.map((item) => item.id === updated.id ? updated : item))} /> :
      <RevisionEditor key={selected.id} book={selected} onClose={() => navigate('/studio')} onPublished={(updated) => setBooks((previous) => previous.map((item) => item.id === updated.id ? updated : item))} />}
  </section>
  if (selectedId && !loading) return <section className="creator-studio"><p>{text('Lucrarea nu este disponibilă.', 'This publication is unavailable.')}</p><button type="button" onClick={() => navigate('/studio')}>{text('Înapoi la studio', 'Back to studio')}</button></section>
  return <section className="creator-studio" aria-labelledby="studio-title">
    <h2 id="studio-title">{text('Studioul meu', 'Creator studio')}</h2>
    <p>{text('Creează o schiță pentru următoarea ta carte. Ea rămâne privată.', 'Create a private draft for your next publication.')}</p>
    <ErrorNotice message={error} />
    {message && <p role="status">{text(...message)}</p>}
    <form className="account-form" onSubmit={createDraft}>
      <label>{text('Titlu', 'Title')}<input name="titlu" maxLength="150" required /></label>
      <label>{text('Descriere', 'Description')}<textarea name="descriere" maxLength="5000" rows="3" /></label>
      <button className="primary-button" type="submit" disabled={busy}>{busy ? text('Se salvează…', 'Saving…') : text('Creează schița', 'Create draft')}</button>
    </form>
    <h3>{text('Lucrările mele', 'My publications')}</h3>
    {loading ? <p>{text('Se încarcă…', 'Loading…')}</p> : books.length ? <ul>{books.map((book) => <li key={book.id}><strong>{book.titlu}</strong> — {book.stare === 'ciorna' ? text('Schiță', 'Draft') : text('Publicată', 'Published')} <button type="button" onClick={() => navigate(`/studio/${book.id}`)}>{book.stare === 'ciorna' ? text('Editează', 'Edit') : text('Creează sau continuă revizia', 'Create or continue revision')}</button></li>)}</ul> : <p>{text('Nu ai încă lucrări.', 'You have no publications yet.')}</p>}
  </section>
}
