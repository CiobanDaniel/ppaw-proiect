import { useState } from 'react'

export default function RevisionEbook({ bookId, chapter, disabled, onUpload, onRemove }) {
  const [file, setFile] = useState(null)
  const key = chapter.id ? `p:${chapter.id}` : `n:${chapter.cheie_noua}`
  const url = chapter.ebook?.sursa === 'revizie'
    ? `/api/studio/carti/${bookId}/revizie/ebook?capitol_cheie=${encodeURIComponent(key)}`
    : `/api/ebookuri/capitol/${chapter.id}`
  return <section aria-label="PDF în revizie">
    <h4>Fișier PDF</h4>
    <p>Schimbările PDF-ului devin publice numai când publici revizia. Maximum 20 MiB.</p>
    {chapter.ebook && <p><a href={url}>Descarcă PDF-ul din revizie</a>{' '}
      <button type="button" disabled={disabled} onClick={() => {
        if (window.confirm('Elimini PDF-ul din revizie? Fișierul publicat se va șterge la publicare.')) onRemove(key)
      }}>Elimină PDF-ul</button></p>}
    <label>PDF nou<input type="file" accept="application/pdf,.pdf" disabled={disabled} onChange={(event) => setFile(event.target.files[0] || null)} /></label>
    <button type="button" disabled={disabled || !file} onClick={async () => {
      if (await onUpload(key, file)) setFile(null)
    }}>{chapter.ebook ? 'Înlocuiește în revizie' : 'Adaugă în revizie'}</button>
    {disabled && <p>Salvează modificările înainte de a schimba PDF-ul.</p>}
  </section>
}
