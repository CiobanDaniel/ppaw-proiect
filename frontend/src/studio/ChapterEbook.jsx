import { useState } from 'react'
import { useText } from '../languageContext'
import ErrorNotice from '../ErrorNotice'

export default function ChapterEbook({ chapter, onChanged }) {
  const text = useText()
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
    if (!window.confirm(text('Ștergi definitiv PDF-ul acestui capitol?', 'Permanently delete this chapter PDF?'))) return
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

  return <section aria-label={text('PDF capitol', 'Chapter PDF')}>
    <h4>{text('Fișier PDF', 'PDF file')}</h4>
    <p>{text('Un fișier PDF per capitol, maximum 20 MiB.', 'One PDF per chapter, maximum 20 MiB.')}</p>
    <ErrorNotice message={error} />
    {chapter.ebook ? <div className="image-actions">
      <a href={`/api/ebookuri/capitol/${chapter.id}`}>{text('Descarcă PDF-ul', 'Download PDF')} ({(chapter.ebook.dimensiune / 1048576).toFixed(2)} MiB)</a>
      <button type="button" disabled={busy} onClick={remove}>{text('Șterge PDF-ul', 'Delete PDF')}</button>
    </div> : <form className="account-form" onSubmit={upload}>
      <label>{text('Fișier PDF', 'PDF file')}<input type="file" name="fisier" accept="application/pdf,.pdf" required /></label>
      <button type="submit" disabled={busy}>{busy ? text('Se încarcă…', 'Uploading…') : text('Adaugă PDF-ul', 'Add PDF')}</button>
    </form>}
  </section>
}
