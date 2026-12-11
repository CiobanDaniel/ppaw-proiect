import { useState } from 'react'
import { useText } from '../languageContext'
import ErrorNotice from '../ErrorNotice'

export default function ChapterEpub({ chapter, onChanged }) {
  const text = useText()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function change(event, remove = false) {
    event.preventDefault()
    if (remove && !window.confirm(text('Ștergi definitiv EPUB-ul din schiță?', 'Permanently delete the EPUB from this draft?'))) return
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
  return <section aria-label={text('EPUB capitol', 'Chapter EPUB')}>
    <h4>{text('Fișier EPUB', 'EPUB file')}</h4><p>{text('Un fișier EPUB per capitol, maximum 20 MiB.', 'One EPUB per chapter, maximum 20 MiB.')}</p>
    <ErrorNotice message={error} />
    {chapter.epub ? <><a href={`/api/epub/capitol/${chapter.id}`}>{text('Descarcă EPUB-ul', 'Download EPUB')}</a>{' '}
      <button type="button" disabled={busy} onClick={(event) => change(event, true)}>{text('Șterge EPUB-ul', 'Delete EPUB')}</button></> :
      <form className="account-form" onSubmit={change}>
        <label>{text('Fișier EPUB', 'EPUB file')}<input type="file" name="fisier" accept="application/epub+zip,.epub" required /></label>
        <button disabled={busy}>{text('Încarcă EPUB', 'Upload EPUB')}</button>
      </form>}
  </section>
}
