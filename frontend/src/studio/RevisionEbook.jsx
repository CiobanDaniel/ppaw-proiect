import { useState } from 'react'
import { useText } from '../languageContext'

export default function RevisionEbook({ bookId, chapter, disabled, onUpload, onRemove }) {
  const text = useText()
  const [file, setFile] = useState(null)
  const key = chapter.id ? `p:${chapter.id}` : `n:${chapter.cheie_noua}`
  const url = chapter.ebook?.sursa === 'revizie'
    ? `/api/studio/carti/${bookId}/revizie/ebook?capitol_cheie=${encodeURIComponent(key)}`
    : `/api/ebookuri/capitol/${chapter.id}`
  return <section aria-label={text('PDF în revizie', 'PDF in revision')}>
    <h4>{text('Fișier PDF', 'PDF file')}</h4>
    <p>{text('Schimbările PDF-ului devin publice numai când publici revizia. Maximum 20 MiB.', 'PDF changes become public when you publish the revision. Maximum 20 MiB.')}</p>
    {chapter.ebook && <p><a href={url}>{text('Descarcă PDF-ul din revizie', 'Download revision PDF')}</a>{' '}
      <button type="button" disabled={disabled} onClick={() => {
        if (window.confirm(text('Elimini PDF-ul din revizie? Fișierul publicat se va șterge la publicare.', 'Remove the PDF from this revision? The published file will be deleted when published.'))) onRemove(key)
      }}>{text('Elimină PDF-ul', 'Remove PDF')}</button></p>}
    <label>{text('PDF nou', 'New PDF')}<input type="file" accept="application/pdf,.pdf" disabled={disabled} onChange={(event) => setFile(event.target.files[0] || null)} /></label>
    <button type="button" disabled={disabled || !file} onClick={async () => {
      if (await onUpload(key, file)) setFile(null)
    }}>{chapter.ebook ? text('Înlocuiește în revizie', 'Replace in revision') : text('Adaugă în revizie', 'Add to revision')}</button>
    {disabled && <p>{text('Salvează modificările înainte de a schimba PDF-ul.', 'Save changes before changing the PDF.')}</p>}
  </section>
}
