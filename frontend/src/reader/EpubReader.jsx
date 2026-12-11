import { useState } from 'react'
import ErrorNotice from '../ErrorNotice'

export default function EpubReader({ chapterId, t }) {
  const [sections, setSections] = useState(null)
  const [index, setIndex] = useState(0)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function open() {
    setLoading(true); setError('')
    try {
      const response = await fetch(`/api/epub/capitol/${chapterId}/citire`, { credentials: 'same-origin' })
      const data = await response.json().catch(() => null)
      if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : t('epubError'))
      setSections(data.sectiuni); setIndex(0)
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }
  return <section aria-label={t('epubOpen')}>
    <ErrorNotice message={error} />
    {!sections ? <button type="button" disabled={loading} onClick={open}>{loading ? t('loadingEpub') : t('epubOpen')}</button> : <>
      <p>{t('epubTextOnly')}</p>
      <p>{index + 1} / {sections.length}</p>
      <div className="reader-content" style={{ whiteSpace: 'pre-wrap' }}>{sections[index]}</div>
      <button type="button" disabled={index === 0} onClick={() => setIndex(index - 1)}>{t('previous')}</button>{' '}
      <button type="button" disabled={index === sections.length - 1} onClick={() => setIndex(index + 1)}>{t('next')}</button>{' '}
      <button type="button" onClick={() => setSections(null)}>{t('close')}</button>
    </>}
  </section>
}
