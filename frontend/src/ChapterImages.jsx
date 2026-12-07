import { useState } from 'react'

export default function ChapterImages({ chapter, onAdded }) {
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

  return <section aria-label="Imagini capitol">
    <h4>Imagini</h4>
    <p>Adaugă paginile în ordinea dorită. PNG, JPEG sau WebP, maximum 5 MiB fiecare și 30 per capitol.</p>
    {error && <p role="alert">{error}</p>}
    {(chapter.imagini || []).map((image) => <figure key={image.id}>
      <img className="chapter-image" src={`/api/imagini/${image.id}`} alt={image.text_alternativ} />
      <figcaption>{image.pozitie}. {image.text_alternativ}</figcaption>
    </figure>)}
    <form className="account-form" onSubmit={upload}>
      <label>Imagine<input type="file" name="fisier" accept="image/png,image/jpeg,image/webp" required /></label>
      <label>Descriere alternativă<input name="text_alternativ" maxLength="250" /></label>
      <button type="submit" disabled={busy}>{busy ? 'Se încarcă…' : 'Adaugă imaginea'}</button>
    </form>
  </section>
}
