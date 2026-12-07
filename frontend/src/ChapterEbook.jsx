import { useState } from 'react'

export default function ChapterEbook({ chapter, onChanged }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function upload(event) {
    event.preventDefault()
    const form = event.currentTarget
    setBusy(true); setError('')
    try {
      const response = await fetch(`/api/ebookuri/capitol/${chapter.id}`, {
        method: 'POST', credentials: 'same-origin', body: new FormData(form),
      })
      const data = await response.json().catch(() => null)
      if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : 'PDF-ul nu a putut fi încărcat.')
      onChanged({ dimensiune: data.dimensiune })
      form.reset()
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  async function remove() {
    if (!window.confirm('Ștergi definitiv PDF-ul acestui capitol?')) return
    setBusy(true); setError('')
    try {
      const response = await fetch(`/api/ebookuri/capitol/${chapter.id}/stergere`, {
        method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: '{}',
      })
      const data = await response.json().catch(() => null)
      if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : 'PDF-ul nu a putut fi șters.')
      onChanged(null)
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  return <section aria-label="PDF capitol">
    <h4>Fișier PDF</h4>
    <p>Un fișier PDF per capitol, maximum 20 MiB.</p>
    {error && <p role="alert">{error}</p>}
    {chapter.ebook ? <div className="image-actions">
      <a href={`/api/ebookuri/capitol/${chapter.id}`}>Descarcă PDF-ul ({(chapter.ebook.dimensiune / 1048576).toFixed(2)} MiB)</a>
      <button type="button" disabled={busy} onClick={remove}>Șterge PDF-ul</button>
    </div> : <form className="account-form" onSubmit={upload}>
      <label>Fișier PDF<input type="file" name="fisier" accept="application/pdf,.pdf" required /></label>
      <button type="submit" disabled={busy}>{busy ? 'Se încarcă…' : 'Adaugă PDF-ul'}</button>
    </form>}
  </section>
}
