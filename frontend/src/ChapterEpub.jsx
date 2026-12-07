import { useState } from 'react'

export default function ChapterEpub({ chapter, onChanged }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function change(event, remove = false) {
    event.preventDefault()
    if (remove && !window.confirm('Ștergi definitiv EPUB-ul din schiță?')) return
    const form = event.currentTarget
    setBusy(true); setError('')
    try {
      const response = await fetch(`/api/epub/capitol/${chapter.id}${remove ? '/stergere' : ''}`, {
        method: 'POST', credentials: 'same-origin',
        ...(remove ? { headers: { 'Content-Type': 'application/json' }, body: '{}' } : { body: new FormData(form) }),
      })
      const data = await response.json().catch(() => null)
      if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : 'Operația EPUB a eșuat.')
      onChanged(remove ? null : { dimensiune: data.dimensiune })
      if (!remove) form.reset()
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  return <section aria-label="EPUB capitol">
    <h4>Fișier EPUB</h4><p>Un fișier EPUB per capitol, maximum 20 MiB.</p>
    {error && <p role="alert">{error}</p>}
    {chapter.epub ? <><a href={`/api/epub/capitol/${chapter.id}`}>Descarcă EPUB-ul</a>{' '}
      <button type="button" disabled={busy} onClick={(event) => change(event, true)}>Șterge EPUB-ul</button></> :
      <form className="account-form" onSubmit={change}>
        <label>Fișier EPUB<input type="file" name="fisier" accept="application/epub+zip,.epub" required /></label>
        <button disabled={busy}>Încarcă EPUB</button>
      </form>}
  </section>
}
