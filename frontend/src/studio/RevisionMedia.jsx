import { useState } from 'react'
import { useText } from '../languageContext'

export default function RevisionMedia({ bookId, chapter, kind, disabled, onUpload, onRemove }) {
  const text = useText()
  const [file, setFile] = useState(null)
  const key = chapter.id ? `p:${chapter.id}` : `n:${chapter.cheie_noua}`
  const media = chapter[kind]
  const label = kind === 'epub' ? 'EPUB' : 'video MP4'
  const url = media?.sursa === 'revizie'
    ? `/api/studio/carti/${bookId}/revizie/media/${kind}?capitol_cheie=${encodeURIComponent(key)}`
    : `/api/${kind}/capitol/${chapter.id}`
  return <section aria-label={text(`${label} în revizie`, `${label} in revision`)}>
    <h4>{label}</h4>
    <p>{text('Schimbările devin vizibile la publicare.', 'Changes become visible on publication.')} Maximum {kind === 'epub' ? 20 : 50} MiB.</p>
    {media && <p><a href={url}>{kind === 'epub' ? text('Descarcă EPUB-ul', 'Download EPUB') : text('Deschide video-ul', 'Open video')}</a>{' '}
      <button type="button" disabled={disabled} onClick={() => {
        if (window.confirm(text(`Elimini ${label} din revizie?`, `Remove ${label} from the revision?`))) onRemove(kind, key)
      }}>{text('Elimină din revizie', 'Remove from revision')}</button></p>}
    <label>{text('Fișier nou', 'New file')}<input type="file" accept={kind === 'epub' ? 'application/epub+zip,.epub' : 'video/mp4,.mp4'} disabled={disabled} onChange={(event) => setFile(event.target.files[0] || null)} /></label>
    <button type="button" disabled={disabled || !file} onClick={async () => {
      if (await onUpload(kind, key, file)) setFile(null)
    }}>{media ? text('Înlocuiește în revizie', 'Replace in revision') : text('Adaugă în revizie', 'Add to revision')}</button>
    {disabled && <p>{text('Salvează modificările înainte de a schimba fișierul.', 'Save changes before changing the file.')}</p>}
  </section>
}
