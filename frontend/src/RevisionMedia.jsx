import { useState } from 'react'

export default function RevisionMedia({ bookId, chapter, kind, disabled, onUpload, onRemove }) {
  const [file, setFile] = useState(null)
  const key = chapter.id ? `p:${chapter.id}` : `n:${chapter.cheie_noua}`
  const media = chapter[kind]
  const label = kind === 'epub' ? 'EPUB' : 'video MP4'
  const url = media?.sursa === 'revizie'
    ? `/api/studio/carti/${bookId}/revizie/media/${kind}?capitol_cheie=${encodeURIComponent(key)}`
    : `/api/${kind}/capitol/${chapter.id}`
  return <section aria-label={`${label} în revizie`}>
    <h4>{label}</h4>
    <p>Schimbările devin vizibile la publicare. Maximum {kind === 'epub' ? 20 : 50} MiB.</p>
    {media && <p><a href={url}>{kind === 'epub' ? 'Descarcă EPUB-ul' : 'Deschide video-ul'}</a>{' '}
      <button type="button" disabled={disabled} onClick={() => {
        if (window.confirm(`Elimini ${label} din revizie?`)) onRemove(kind, key)
      }}>Elimină din revizie</button></p>}
    <label>Fișier nou<input type="file" accept={kind === 'epub' ? 'application/epub+zip,.epub' : 'video/mp4,.mp4'} disabled={disabled} onChange={(event) => setFile(event.target.files[0] || null)} /></label>
    <button type="button" disabled={disabled || !file} onClick={async () => {
      if (await onUpload(kind, key, file)) setFile(null)
    }}>{media ? 'Înlocuiește în revizie' : 'Adaugă în revizie'}</button>
    {disabled && <p>Salvează modificările înainte de a schimba fișierul.</p>}
  </section>
}
