import { useEffect, useState } from 'react'
import ErrorNotice from '../ErrorNotice'
import { LanguageContext } from '../languageContext'
import { useContext } from 'react'

export default function ChapterComments({ chapterId, t }) {
  const language = useContext(LanguageContext)
  const [comments, setComments] = useState([])
  const [loading, setLoading] = useState(true)
  const [user, setUser] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [content, setContent] = useState('')
  const base = `/api/v1/capitole/${chapterId}/comentarii`

  async function load() {
    const response = await fetch(base, { credentials: 'same-origin' })
    if (!response.ok) throw new Error(t('commentsError'))
    setComments(await response.json())
  }
  useEffect(() => {
    let active = true
    Promise.all([fetch(base, { credentials: 'same-origin' }), fetch('/api/cont/me', { credentials: 'same-origin' })])
      .then(async ([list, account]) => {
        if (!list.ok) throw new Error(t('commentsError'))
        const [items, profile] = await Promise.all([list.json(), account.ok ? account.json() : Promise.resolve({ utilizator: null })])
        if (active) { setComments(items); setUser(profile.utilizator) }
      }).catch((err) => { if (active) setError(err.message) }).finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [base, t])

  async function submit(event) {
    event.preventDefault(); setBusy(true); setError('')
    try {
      const response = await fetch(base, { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ continut: content }) })
      const data = await response.json().catch(() => null)
      if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : t('commentsError'))
      setContent(''); await load()
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  async function remove(id) {
    if (!window.confirm(t('commentDeleteConfirm'))) return
    setBusy(true); setError('')
    try {
      const response = await fetch(`${base}/${id}/stergere`, { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: '{}' })
      if (!response.ok) throw new Error(t('commentsError'))
      await load()
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  return <section aria-label={t('comments')}>
    <h2>{t('comments')}</h2><ErrorNotice message={error} />
    {user ? <form onSubmit={submit}><label>{t('commentWrite')}<textarea value={content} maxLength="2000" required onChange={(event) => setContent(event.target.value)} /></label><button disabled={busy}>{t('commentSend')}</button></form> : <p>{t('commentLogin')}</p>}
    {loading ? <p role="status">{t('loadingComments')}</p> : error && comments.length === 0 ? null : comments.length === 0 ? <p>{t('noComments')}</p> : <ul>{comments.map((comment) => <li key={comment.id}>
      <strong>{comment.autor}</strong> <small>{comment.data_crearii ? new Date(comment.data_crearii).toLocaleString(language) : ''}</small>
      <p style={{ whiteSpace: 'pre-wrap' }}>{comment.continut}</p>
      {user?.id === comment.id_utilizator && <button type="button" disabled={busy} onClick={() => remove(comment.id)}>{t('commentDelete')}</button>}
    </li>)}</ul>}
  </section>
}
