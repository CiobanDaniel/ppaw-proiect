import { useState } from 'react'

export default function ChapterVideo({ chapter, onChanged }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function change(event, remove = false) {
    event.preventDefault()
    if (remove && !window.confirm('Ștergi definitiv video-ul din schiță?')) return
    const form = event.currentTarget
    setBusy(true); setError('')
    try {
      const response = await fetch(`/api/video/capitol/${chapter.id}${remove ? '/stergere' : ''}`, {
        method: 'POST', credentials: 'same-origin',
        ...(remove ? { headers: { 'Content-Type': 'application/json' }, body: '{}' } : { body: new FormData(form) }),
      })
      const data = await response.json().catch(() => null)
      if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : 'Operația video a eșuat.')
      onChanged(remove ? null : { dimensiune: data.dimensiune })
      if (!remove) form.reset()
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  return <section aria-label="Video capitol">
    <h4>Video MP4</h4><p>Un fișier MP4 per capitol, maximum 50 MiB.</p>
    {error && <p role="alert">{error}</p>}
    {chapter.video ? <><video controls preload="metadata" style={{ maxWidth: '100%' }} src={`/api/video/capitol/${chapter.id}`} />
      <button type="button" disabled={busy} onClick={(event) => change(event, true)}>Șterge video-ul</button></> :
      <form className="account-form" onSubmit={change}>
        <label>Fișier MP4<input type="file" name="fisier" accept="video/mp4,.mp4" required /></label>
        <button disabled={busy}>Încarcă video</button>
      </form>}
  </section>
}
