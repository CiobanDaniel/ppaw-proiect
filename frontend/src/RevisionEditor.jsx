import { useEffect, useState } from 'react'
import ChapterContent from './ChapterContent'
import RevisionImages from './studio/RevisionImages'
import RevisionEbook from './studio/RevisionEbook'
import RevisionMedia from './studio/RevisionMedia'
import { useText } from './languageContext'
import ErrorNotice from './ErrorNotice'

function sortedImages(revision) {
  return { ...revision, capitole: revision.capitole.map((chapter) => ({
    ...chapter, imagini: [...chapter.imagini].sort((a, b) => a.pozitie - b.pozitie),
  })) }
}

async function request(bookId, path, body = {}) {
  const response = await fetch(`/api/studio/carti/${bookId}/revizie${path}`, {
    method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  })
  const data = await response.json().catch(() => null)
  if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : 'Operația nu a putut fi finalizată.')
  return data
}

export default function RevisionEditor({ book, onClose, onPublished }) {
  const text = useText()
  const [revision, setRevision] = useState(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const [dirty, setDirty] = useState(false)

  useEffect(() => {
    let active = true
    request(book.id, '').then((data) => { if (active) setRevision(sortedImages(data)) })
      .catch((err) => { if (active) setError(err.message) })
    return () => { active = false }
  }, [book.id])

  useEffect(() => {
    if (!dirty) return
    const guard = (event) => {
      if (!window.confirm(text('Ai modificări nesalvate. Părăsești revizia?', 'You have unsaved changes. Leave this revision?'))) event.preventDefault()
    }
    const beforeUnload = (event) => { event.preventDefault(); event.returnValue = '' }
    window.addEventListener('creatorhub:before-navigate', guard)
    window.addEventListener('beforeunload', beforeUnload)
    return () => { window.removeEventListener('creatorhub:before-navigate', guard); window.removeEventListener('beforeunload', beforeUnload) }
  }, [dirty, text])

  function changeField(name, value) {
    setRevision((previous) => ({ ...previous, [name]: value }))
    setDirty(true)
  }

  function changeChapter(key, name, value) {
    setRevision((previous) => ({ ...previous, capitole: previous.capitole.map((chapter) => (chapter.id ?? chapter.cheie_noua) === key ? { ...chapter, [name]: value } : chapter) }))
    setDirty(true)
  }

  function addChapter() {
    setRevision((previous) => ({ ...previous, capitole: [...previous.capitole, {
      id: null, cheie_noua: crypto.randomUUID(), numar: Math.max(0, ...previous.capitole.map((item) => item.numar || 0)) + 1,
      titlu: '', continut: '', format_continut: 'markdown', imagini: [],
    }] }))
    setDirty(true)
  }

  async function save(event) {
    event.preventDefault()
    setBusy(true); setError(''); setMessage('')
    try {
      const payload = { versiune: revision.versiune, titlu: revision.titlu, descriere: revision.descriere,
        capitole: revision.capitole.map(({ id, cheie_noua, numar, titlu, continut, format_continut, imagini }) => ({ id, cheie_noua, numar, titlu, continut, format_continut, imagini_chei: imagini.map((image) => `${image.sursa === 'revizie' ? 'r' : 'p'}:${image.id}`) })) }
      const saved = await request(book.id, '/salvare', payload)
      setRevision(sortedImages(saved)); setDirty(false); setMessage(['Revizia a fost salvată. Cititorii văd în continuare versiunea publicată.', 'The revision was saved. Readers still see the published version.'])
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  async function publish() {
    if (dirty || !window.confirm(text('Publici revizia salvată? Cititorii vor vedea noua versiune, iar imaginile eliminate vor fi șterse definitiv.', 'Publish the saved revision? Readers will see the new version and removed images will be permanently deleted.'))) return
    setBusy(true); setError('')
    try {
      const published = await request(book.id, '/publicare', { versiune: revision.versiune })
      onPublished(published); onClose()
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  async function reset() {
    if (!window.confirm(text('Înlocuiești revizia cu versiunea publicată acum? Toate modificările din revizie vor fi pierdute.', 'Reset the revision to the published version? All revision changes will be lost.'))) return
    setBusy(true); setError(''); setMessage('')
    try {
      const current = await request(book.id, '/resetare', { versiune: revision.versiune })
      setRevision(sortedImages(current)); setDirty(false); setMessage(['Revizia a fost resetată la versiunea publicată.', 'The revision was reset to the published version.'])
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  async function uploadImage(chapter, file, alt) {
    setBusy(true); setError(''); setMessage('')
    const form = new FormData()
    form.append('fisier', file)
    form.append('text_alternativ', alt)
    form.append('versiune', revision.versiune)
    form.append('capitol_cheie', chapter.id ? `p:${chapter.id}` : `n:${chapter.cheie_noua}`)
    try {
      const response = await fetch(`/api/studio/carti/${book.id}/revizie/imagini`, { method: 'POST', credentials: 'same-origin', body: form })
      const data = await response.json().catch(() => null)
      if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : 'Imaginea nu a putut fi încărcată.')
      setRevision(sortedImages(data)); setMessage(['Imaginea a fost încărcată în revizia privată.', 'The image was uploaded to the private revision.'])
      return true
    } catch (err) { setError(err.message); return false } finally { setBusy(false) }
  }

  async function changePdf(key, file) {
    setBusy(true); setError(''); setMessage('')
    try {
      let data
      if (file) {
        const form = new FormData()
        form.append('fisier', file); form.append('versiune', revision.versiune); form.append('capitol_cheie', key)
        const response = await fetch(`/api/studio/carti/${book.id}/revizie/ebook`, { method: 'POST', credentials: 'same-origin', body: form })
        data = await response.json().catch(() => null)
        if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : 'PDF-ul nu a putut fi încărcat.')
      } else {
        data = await request(book.id, '/ebook/stergere', { versiune: revision.versiune, capitol_cheie: key })
      }
      setRevision(sortedImages(data)); setMessage(['PDF-ul a fost actualizat în revizia privată.', 'The PDF was updated in the private revision.'])
      return true
    } catch (err) { setError(err.message); return false } finally { setBusy(false) }
  }

  async function changeMedia(kind, key, file) {
    setBusy(true); setError(''); setMessage('')
    try {
      let data
      if (file) {
        const form = new FormData()
        form.append('fisier', file); form.append('versiune', revision.versiune); form.append('capitol_cheie', key)
        const response = await fetch(`/api/studio/carti/${book.id}/revizie/media/${kind}`, { method: 'POST', credentials: 'same-origin', body: form })
        data = await response.json().catch(() => null)
        if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : 'Fișierul nu a putut fi încărcat.')
      } else {
        data = await request(book.id, `/media/${kind}/stergere`, { versiune: revision.versiune, capitol_cheie: key })
      }
      setRevision(sortedImages(data)); setMessage(['Fișierul a fost actualizat în revizia privată.', 'The file was updated in the private revision.'])
      return true
    } catch (err) { setError(err.message); return false } finally { setBusy(false) }
  }

  return <section className="draft-editor" aria-label={text('Revizie carte publicată', 'Published book revision')}>
    <h3>{text('Revizie privată', 'Private revision')}</h3>
    <p>{text('Versiunea actuală rămâne vizibilă cititorilor până când publici revizia. Capitolele noi sunt gratuite și devin publice odată cu revizia.', 'Readers see the current version until you publish the revision. New chapters are free and become public with the revision.')}</p>
    <ErrorNotice message={error} />{message && <p role="status">{text(...message)}</p>}
    {!revision ? (!error && <p>{text('Se încarcă revizia…', 'Loading revision…')}</p>) : <>
      <form className="account-form" onSubmit={save}>
        <label>{text('Titlul cărții', 'Book title')}<input value={revision.titlu} onChange={(event) => changeField('titlu', event.target.value)} maxLength="150" required disabled={busy} /></label>
        <label>{text('Descriere', 'Description')}<textarea value={revision.descriere} onChange={(event) => changeField('descriere', event.target.value)} maxLength="5000" rows="3" disabled={busy} /></label>
        {revision.capitole.map((chapter) => <fieldset key={chapter.id ?? chapter.cheie_noua} disabled={busy}>
          <legend>{chapter.id ? `${text('Capitolul', 'Chapter')} ${chapter.numar}` : text('Capitol nou', 'New chapter')}</legend>
          {!chapter.id && <label>{text('Număr', 'Number')}<input type="number" min="1" max="2147483647" value={chapter.numar} onChange={(event) => changeChapter(chapter.cheie_noua, 'numar', Number(event.target.value))} required /></label>}
          <label>{text('Titlu', 'Title')}<input value={chapter.titlu} onChange={(event) => changeChapter(chapter.id ?? chapter.cheie_noua, 'titlu', event.target.value)} maxLength="150" required /></label>
          <label>Format<select value={chapter.format_continut} onChange={(event) => changeChapter(chapter.id ?? chapter.cheie_noua, 'format_continut', event.target.value)}><option value="text">{text('Text simplu', 'Plain text')}</option><option value="markdown">{text('Text formatat', 'Formatted text')}</option></select></label>
          <label>Text<textarea value={chapter.continut} onChange={(event) => changeChapter(chapter.id ?? chapter.cheie_noua, 'continut', event.target.value)} maxLength="200000" rows="8" /></label>
          <RevisionEbook bookId={book.id} chapter={chapter} disabled={busy || dirty} onUpload={changePdf} onRemove={(key) => changePdf(key, null)} />
          {['epub', 'video'].map((kind) => <RevisionMedia key={kind} kind={kind} bookId={book.id} chapter={chapter} disabled={busy || dirty} onUpload={changeMedia} onRemove={(type, key) => changeMedia(type, key, null)} />)}
          {chapter.imagini.length > 0 && <p>{text('Referințe disponibile', 'Available references')}: {chapter.imagini.map((image) => `[${image.sursa === 'revizie' ? 'imagine-noua' : 'imagine'}:${image.id}]`).join(' ')}</p>}
          <details><summary>{text('Previzualizare', 'Preview')}</summary><ChapterContent content={chapter.continut} format={chapter.format_continut} images={chapter.imagini} /></details>
          <RevisionImages images={chapter.imagini} disabled={busy || dirty} onUpload={(file, alt) => uploadImage(chapter, file, alt)} onChange={(images) => changeChapter(chapter.id ?? chapter.cheie_noua, 'imagini', images)} />
          {!chapter.id && <button type="button" onClick={() => { setRevision((previous) => ({ ...previous, capitole: previous.capitole.filter((item) => item.cheie_noua !== chapter.cheie_noua) })); setDirty(true) }}>{text('Elimină capitolul nou din revizie', 'Remove new chapter from revision')}</button>}
        </fieldset>)}
        <button type="button" disabled={busy} onClick={addChapter}>{text('Adaugă capitol în revizie', 'Add chapter to revision')}</button>
        <button className="primary-button" disabled={busy}>{text('Salvează revizia', 'Save revision')}</button>
      </form>
      {dirty && <p>{text('Salvează modificările înainte de publicare.', 'Save changes before publishing.')}</p>}
      <button type="button" className="primary-button" disabled={busy || dirty} onClick={publish}>{text('Publică revizia salvată', 'Publish saved revision')}</button>
      <button type="button" disabled={busy} onClick={reset}>{text('Resetează la versiunea publicată', 'Reset to published version')}</button>
    </>}
    <button type="button" disabled={busy} onClick={onClose}>{text('Înapoi la studio', 'Back to studio')}</button>
  </section>
}
