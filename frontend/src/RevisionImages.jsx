export default function RevisionImages({ images, onChange }) {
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
    {images.map((image, index) => <figure key={image.id}>
      <img className="chapter-image" src={`/api/imagini/${image.id}`} alt={image.text_alternativ} />
      <figcaption>{index + 1}. {image.text_alternativ}</figcaption>
      <div className="image-actions">
        <button type="button" disabled={index === 0} onClick={() => move(index, -1)} aria-label={`Mută imaginea ${index + 1} mai sus`}>↑ Mai sus</button>
        <button type="button" disabled={index === images.length - 1} onClick={() => move(index, 1)} aria-label={`Mută imaginea ${index + 1} mai jos`}>↓ Mai jos</button>
        <button type="button" onClick={() => {
          if (window.confirm('Elimini această imagine din revizie? Va fi ștearsă definitiv la publicare.')) onChange(images.filter((item) => item.id !== image.id))
        }}>Elimină din revizie</button>
      </div>
    </figure>)}
  </section>
}
