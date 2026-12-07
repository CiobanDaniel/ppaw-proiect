import { useState } from 'react'

export default function ChapterImages({ chapter, onAdded, onChanged }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function upload(event) {
    event.preventDefault()
    const form = event.currentTarget
    setError(''); setBusy(true)
    try {
      const response = await fetch(`/api/imagini/capitol/${chapter.id}`, {
        method: 'POST', credentials: 'same-origin', body: new FormData(form),
      })
      const result = await response.json().catch(() => null)
      if (!response.ok) throw new Error(typeof result?.detail === 'string' ? result.detail : 'Imaginea nu a putut fi încărcată.')
      onAdded(result)
      form.reset()
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  async function updateImages(path, body) {
    setError(''); setBusy(true)
    try {
      const response = await fetch(`/api/imagini/capitol/${chapter.id}/${path}`, {
        method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      })
      const result = await response.json().catch(() => null)
      if (!response.ok) throw new Error(typeof result?.detail === 'string' ? result.detail : 'Operația nu a putut fi finalizată.')
      return result
    } catch (err) { setError(err.message); return null } finally { setBusy(false) }
  }

  async function move(index, direction) {
    const images = chapter.imagini || []
    const ids = images.map((image) => image.id)
    const destination = index + direction
    if (destination < 0 || destination >= ids.length) return
    ;[ids[index], ids[destination]] = [ids[destination], ids[index]]
    const result = await updateImages('ordine', { ids })
    if (result) onChanged(result)
  }

  async function remove(image) {
    if (!window.confirm('Ștergi definitiv această imagine din capitol?')) return
    const result = await updateImages(`${image.id}/stergere`, {})
    if (result) onChanged((chapter.imagini || []).filter((item) => item.id !== image.id))
  }

  return <section aria-label="Imagini capitol">
    <h4>Imagini</h4>
    <p>PNG, JPEG sau WebP, maximum 5 MiB fiecare și 30 per capitol.</p>
    {error && <p role="alert">{error}</p>}
    {(chapter.imagini || []).map((image, index, images) => <figure key={image.id}>
      <img className="chapter-image" src={`/api/imagini/${image.id}`} alt={image.text_alternativ} />
      <figcaption>{index + 1}. {image.text_alternativ}</figcaption>
      <div className="image-actions">
        <button type="button" disabled={busy || index === 0} onClick={() => move(index, -1)} aria-label={`Mută imaginea ${index + 1} mai sus`}>↑ Mai sus</button>
        <button type="button" disabled={busy || index === images.length - 1} onClick={() => move(index, 1)} aria-label={`Mută imaginea ${index + 1} mai jos`}>↓ Mai jos</button>
        <button type="button" disabled={busy} onClick={() => remove(image)}>Șterge</button>
      </div>
    </figure>)}
    <form className="account-form" onSubmit={upload}>
      <label>Imagine<input type="file" name="fisier" accept="image/png,image/jpeg,image/webp" required /></label>
      <label>Descriere alternativă<input name="text_alternativ" maxLength="250" /></label>
      <button type="submit" disabled={busy}>{busy ? 'Se încarcă…' : 'Adaugă imaginea'}</button>
    </form>
  </section>
}
