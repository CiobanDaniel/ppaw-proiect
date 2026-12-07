import { useState } from 'react'

export default function RevisionImages({ images, onChange, onUpload, disabled }) {
  const [file, setFile] = useState(null)
  const [alt, setAlt] = useState('')
  function move(index, direction) {
    const target = index + direction
    if (target < 0 || target >= images.length) return
    const reordered = [...images]
    ;[reordered[index], reordered[target]] = [reordered[target], reordered[index]]
    onChange(reordered)
  }

  return <section aria-label="Imaginile capitolului din revizie">
    <h4>Imaginile capitolului</h4>
    <p>Ordinea și eliminările sunt aplicate numai când publici revizia. Ștergerea la publicare este definitivă.</p>
    {images.length === 0 && <p>Nu sunt imagini în această revizie.</p>}
    {images.map((image, index) => <figure key={`${image.sursa || 'public'}-${image.id}`}>
      <img className="chapter-image" src={image.sursa === 'revizie' ? `/api/studio/revizie-imagini/${image.id}` : `/api/imagini/${image.id}`} alt={image.text_alternativ} />
      <figcaption>{index + 1}. {image.text_alternativ}</figcaption>
      <div className="image-actions">
        <button type="button" disabled={index === 0} onClick={() => move(index, -1)} aria-label={`Mută imaginea ${index + 1} mai sus`}>↑ Mai sus</button>
        <button type="button" disabled={index === images.length - 1} onClick={() => move(index, 1)} aria-label={`Mută imaginea ${index + 1} mai jos`}>↓ Mai jos</button>
        <button type="button" onClick={() => {
          if (window.confirm('Elimini această imagine din revizie? Imaginile publicate eliminate vor fi șterse definitiv la publicare.')) onChange(images.filter((item) => item !== image))
        }}>Elimină din revizie</button>
      </div>
    </figure>)}
    <label>Imagine nouă<input type="file" accept="image/png,image/jpeg,image/webp" onChange={(event) => setFile(event.target.files[0] || null)} /></label>
    <label>Descriere alternativă<input value={alt} onChange={(event) => setAlt(event.target.value)} maxLength="250" /></label>
    <button type="button" disabled={!file || disabled} onClick={async () => {
      if (await onUpload(file, alt)) { setFile(null); setAlt('') }
    }}>Încarcă în revizie</button>
    {disabled && <p>Salvează revizia înainte de încărcare.</p>}
  </section>
}
