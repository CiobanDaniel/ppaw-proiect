import { useState } from 'react'
import { useText } from '../languageContext'

export default function RevisionImages({ images, onChange, onUpload, disabled }) {
  const text = useText()
  const [file, setFile] = useState(null)
  const [alt, setAlt] = useState('')
  function move(index, direction) {
    const target = index + direction
    if (target < 0 || target >= images.length) return
    const reordered = [...images]
    ;[reordered[index], reordered[target]] = [reordered[target], reordered[index]]
    onChange(reordered)
  }

  return <section aria-label={text('Imaginile capitolului din revizie', 'Chapter images in revision')}>
    <h4>{text('Imaginile capitolului', 'Chapter images')}</h4>
    <p>{text('Ordinea și eliminările sunt aplicate numai când publici revizia. Ștergerea la publicare este definitivă.', 'Order and removals are applied when you publish. Deletion on publication is permanent.')}</p>
    {images.length === 0 && <p>{text('Nu sunt imagini în această revizie.', 'There are no images in this revision.')}</p>}
    {images.map((image, index) => <figure key={`${image.sursa || 'public'}-${image.id}`}>
      <img className="chapter-image" src={image.sursa === 'revizie' ? `/api/studio/revizie-imagini/${image.id}` : `/api/imagini/${image.id}`} alt={image.text_alternativ} />
      <figcaption>{index + 1}. {image.text_alternativ}</figcaption>
      <div className="image-actions">
        <button type="button" disabled={index === 0} onClick={() => move(index, -1)} aria-label={text(`Mută imaginea ${index + 1} mai sus`, `Move image ${index + 1} up`)}>↑ {text('Mai sus', 'Move up')}</button>
        <button type="button" disabled={index === images.length - 1} onClick={() => move(index, 1)} aria-label={text(`Mută imaginea ${index + 1} mai jos`, `Move image ${index + 1} down`)}>↓ {text('Mai jos', 'Move down')}</button>
        <button type="button" onClick={() => {
          if (window.confirm(text('Elimini această imagine din revizie? Imaginile publicate eliminate vor fi șterse definitiv la publicare.', 'Remove this image from the revision? Published images will be permanently deleted upon publication.'))) onChange(images.filter((item) => item !== image))
        }}>{text('Elimină din revizie', 'Remove from revision')}</button>
      </div>
    </figure>)}
    <label>{text('Imagine nouă', 'New image')}<input type="file" accept="image/png,image/jpeg,image/webp" onChange={(event) => setFile(event.target.files[0] || null)} /></label>
    <label>{text('Descriere alternativă', 'Alternative text')}<input value={alt} onChange={(event) => setAlt(event.target.value)} maxLength="250" /></label>
    <button type="button" disabled={!file || disabled} onClick={async () => {
      if (await onUpload(file, alt)) { setFile(null); setAlt('') }
    }}>{text('Încarcă în revizie', 'Upload to revision')}</button>
    {disabled && <p>{text('Salvează revizia înainte de încărcare.', 'Save the revision before uploading.')}</p>}
  </section>
}
