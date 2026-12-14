import { useEffect, useMemo, useRef, useState } from 'react'
import ReaderPage from '../reader/ReaderPage'
import PublicationPage from './PublicationPage'
import { messageFrom, requestJson } from '../api'
import ErrorNotice from '../ErrorNotice'

export default function PublicCatalog({ language, t }) {
  const [carti, setCarti] = useState([])
  const [carteSelectata, setCarteSelectata] = useState(null)
  const [capitolCitit, setCapitolCitit] = useState(null)
  const [readingChapter, setReadingChapter] = useState(false)
  const [actionBusy, setActionBusy] = useState(false)
  const [incarca, setIncarca] = useState(true)
  const [eroare, setEroare] = useState('')
  const [cautare, setCautare] = useState('')
  const [categorieActiva, setCategorieActiva] = useState('__all__')
  const [sortOrder, setSortOrder] = useState('recent')
  const [libraryMessage, setLibraryMessage] = useState('')
  const [reloadCatalog, setReloadCatalog] = useState(0)
  const [openingBook, setOpeningBook] = useState(null)
  const bookRequest = useRef(0)
  const chapterRequest = useRef(0)

  useEffect(() => {
    let active = true
    requestJson('/carti')
      .then((books) => { if (active) setCarti(books) })
      .catch((error) => { if (active) setEroare(messageFrom(error)) })
      .finally(() => { if (active) setIncarca(false) })
    return () => { active = false }
  }, [reloadCatalog])

  function retryCatalog() {
    setEroare('')
    setIncarca(true)
    setReloadCatalog((version) => version + 1)
  }

  function resetFilters() {
    setCautare('')
    setCategorieActiva('__all__')
    setSortOrder('recent')
  }

  useEffect(() => {
    const requestRef = bookRequest
    const syncBookWithUrl = () => {
      const version = ++requestRef.current
      setOpeningBook(null)
      if (window.location.pathname !== '/') return
      const bookId = new URLSearchParams(window.location.search).get('book')
      chapterRequest.current++
      setReadingChapter(false)
      setCapitolCitit(null)
      setEroare('')
      if (!bookId || !/^[1-9]\d*$/.test(bookId)) {
        setCarteSelectata(null)
        return
      }
      requestJson(`/carti/${bookId}`)
        .then((book) => { if (version === requestRef.current) setCarteSelectata(book) })
        .catch((error) => { if (version === requestRef.current) { setCarteSelectata(null); setEroare(messageFrom(error)) } })
    }
    syncBookWithUrl()
    window.addEventListener('popstate', syncBookWithUrl)
    return () => { requestRef.current++; window.removeEventListener('popstate', syncBookWithUrl) }
  }, [])

  useEffect(() => {
    const showCatalog = () => { bookRequest.current++; chapterRequest.current++; setReadingChapter(false); setOpeningBook(null); setCarteSelectata(null); setCapitolCitit(null); setEroare('') }
    const showSearch = () => { showCatalog(); window.setTimeout(() => document.getElementById('catalog-search')?.focus(), 0) }
    window.addEventListener('creatorhub:catalog', showCatalog)
    window.addEventListener('creatorhub:search', showSearch)
    return () => { window.removeEventListener('creatorhub:catalog', showCatalog); window.removeEventListener('creatorhub:search', showSearch) }
  }, [])

  useEffect(() => {
    const openBook = (event) => {
      const version = ++bookRequest.current
      setEroare(''); setCapitolCitit(null); setLibraryMessage('')
      requestJson(`/carti/${event.detail}`).then((book) => { if (version === bookRequest.current) { window.history.pushState({}, '', `/?book=${book.id}`); setCarteSelectata(book); window.scrollTo({ top: 0, behavior: 'smooth' }) } })
        .catch((error) => { if (version === bookRequest.current) setEroare(messageFrom(error)) })
    }
    window.addEventListener('creatorhub:openbook', openBook)
    return () => window.removeEventListener('creatorhub:openbook', openBook)
  }, [])

  const categorii = useMemo(() => ['__all__', ...new Set(carti.flatMap((carte) => carte.categorii))], [carti])
  const cartiFiltrate = useMemo(() => {
    const termen = cautare.trim().toLocaleLowerCase(language)
    const matches = carti.filter((carte) => (categorieActiva === '__all__' || carte.categorii.includes(categorieActiva)) &&
      (!termen || `${carte.titlu} ${carte.autor || ''} ${carte.descriere || ''}`.toLocaleLowerCase(language).includes(termen)))
    return sortOrder === 'title' ? matches.sort((a, b) => a.titlu.localeCompare(b.titlu, language, { sensitivity: 'base' })) : matches
  }, [carti, cautare, categorieActiva, language, sortOrder])

  async function deschideCarte(carteId) {
    chapterRequest.current++
    setReadingChapter(false)
    setEroare('')
    setCapitolCitit(null)
    setLibraryMessage('')
    const version = ++bookRequest.current
    setOpeningBook(carteId)
    try {
      const book = await requestJson(`/carti/${carteId}`)
      if (version !== bookRequest.current) return
      window.history.pushState({}, '', `/?book=${book.id}`)
      setCarteSelectata(book)
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } catch (error) {
      if (version === bookRequest.current) setEroare(messageFrom(error))
    } finally {
      if (version === bookRequest.current) setOpeningBook(null)
    }
  }

  async function adaugaBiblioteca() {
    setEroare(''); setLibraryMessage(''); setActionBusy(true)
    try {
      const response = await fetch(`/api/cont/biblioteca/${carteSelectata.id}`, {
        method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: '{}',
      })
      const data = await response.json().catch(() => null)
      if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : t('libraryError'))
      setLibraryMessage('libraryAdded')
    } catch (error) { setEroare(messageFrom(error)) } finally { setActionBusy(false) }
  }

  async function citesteCapitol(capitolId) {
    setEroare('')
    const version = ++chapterRequest.current
    setReadingChapter(true)
    try {
      const chapter = await requestJson(`/capitole/${capitolId}/citire`)
      if (version !== chapterRequest.current) return
      setCapitolCitit(chapter)
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } catch (error) {
      if (version === chapterRequest.current) setEroare(messageFrom(error))
    } finally {
      if (version === chapterRequest.current) setReadingChapter(false)
    }
  }

  async function deblocheazaCapitol(capitol) {
    if (!window.confirm(`${t('unlockConfirm')} ${capitol.cost_puncte} ${t('points')}?`)) return
    setEroare(''); setActionBusy(true)
    try {
      const response = await fetch(`/api/v1/capitole/${capitol.id}/deblocare`, {
        method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ cost_puncte: capitol.cost_puncte }),
      })
      const data = await response.json().catch(() => null)
      if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : t('unlockError'))
      window.dispatchEvent(new CustomEvent('creatorhub:points', { detail: data.puncte }))
      await citesteCapitol(capitol.id)
    } catch (error) { setEroare(messageFrom(error)) } finally { setActionBusy(false) }
  }

  async function ramburseazaCapitol(capitol) {
    if (!window.confirm(t('refundConfirm'))) return
    setEroare(''); setActionBusy(true)
    try {
      const response = await fetch(`/api/v1/capitole/${capitol.id}/rambursare`, {
        method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: '{}',
      })
      const data = await response.json().catch(() => null)
      if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : t('refundError'))
      window.dispatchEvent(new CustomEvent('creatorhub:points', { detail: data.puncte }))
      setLibraryMessage('refundDone')
    } catch (error) { setEroare(messageFrom(error)) } finally { setActionBusy(false) }
  }

  if (capitolCitit) {
    const chapterIndex = carteSelectata?.capitole.findIndex((chapter) => chapter.id === capitolCitit.id) ?? -1
    return <ReaderPage chapter={capitolCitit} book={carteSelectata} error={eroare} busy={readingChapter} t={t}
      previous={chapterIndex > 0 ? carteSelectata.capitole[chapterIndex - 1] : null}
      next={chapterIndex >= 0 ? carteSelectata.capitole[chapterIndex + 1] : null}
      onRead={citesteCapitol} onBack={() => { chapterRequest.current++; setReadingChapter(false); setEroare(''); setCapitolCitit(null) }} />
  }

  if (carteSelectata) {
    return <PublicationPage book={carteSelectata} error={eroare} message={libraryMessage}
      busy={readingChapter || actionBusy} t={t} onLibrary={adaugaBiblioteca} onRead={citesteCapitol}
      onUnlock={deblocheazaCapitol} onRefund={ramburseazaCapitol}
      onBack={() => { window.history.pushState({}, '', '/'); setCarteSelectata(null); setEroare('') }} />
  }

  return (
    <main>
      <header className="hero-section">
        <div className="hero-copy"><p className="eyebrow"><span>✳</span> {t('featured')}</p>
          <h1>{t('featuredIntro')}</h1><p>{t('featuredDesc')}</p>
          <a className="hero-action" href="#catalog">{t('exploreCatalog')} <span aria-hidden="true">↗</span></a>
        </div>
        {carti[0] && <button className="featured-book" type="button" disabled={openingBook !== null} onClick={() => deschideCarte(carti[0].id)} aria-label={`${t('view')}: ${carti[0].titlu}`}>
          <span className="featured-orbit orbit-one" aria-hidden="true"></span><span className="featured-orbit orbit-two" aria-hidden="true"></span>
          <span className="featured-cover">{carti[0].url_imagine_coperta ? <img src={carti[0].url_imagine_coperta} alt="" /> : <span>{carti[0].titlu.slice(0, 2).toUpperCase()}</span>}</span>
          <span className="featured-caption"><strong>{carti[0].titlu}</strong><small>{carti[0].autor || t('author')}</small></span>
        </button>}
      </header>
      <section className="catalog" id="catalog" aria-labelledby="catalog-title">
        <div className="section-heading"><div><p className="eyebrow">{t('catalog')}</p><h2 id="catalog-title">{t('browse')}</h2><p className="section-subtitle">{t('sectionSubtitle')}</p></div><span role="status" aria-live="polite">{!incarca && !eroare ? `${cartiFiltrate.length} ${t('available')}` : ''}</span></div>
        <ErrorNotice message={eroare} className="notice error" />
        {eroare && carti.length === 0 && <button className="text-button" type="button" onClick={retryCatalog}>{t('retry')}</button>}
        <div className="catalog-tools"><label className="search-field">{t('search')}<input id="catalog-search" type="search" value={cautare} onChange={(event) => setCautare(event.target.value)} placeholder={t('placeholder')} /></label><label className="catalog-sort">{t('sortBy')}<select value={sortOrder} onChange={(event) => setSortOrder(event.target.value)}><option value="recent">{t('sortRecent')}</option><option value="title">{t('sortTitle')}</option></select></label><div className="category-filters" role="group" aria-label={t('categories')}>{categorii.map((categorie) => <button key={categorie} type="button" className={categorieActiva === categorie ? 'filter-button active' : 'filter-button'} aria-pressed={categorieActiva === categorie} onClick={() => setCategorieActiva(categorie)}>{categorie === '__all__' ? t('all') : categorie}</button>)}</div></div>
        {incarca ? <p className="loading" role="status">{t('loading')}</p> : (
          <div className="book-grid">{cartiFiltrate.map((carte) => (
            <article className="book-card" key={carte.id}>
              <div className="book-cover" aria-hidden="true">{carte.url_imagine_coperta ? <img src={carte.url_imagine_coperta} alt="" /> : carte.titlu.slice(0, 2).toUpperCase()}</div>
              <div className="book-card-content"><p className="author">{carte.autor || t('author')}</p><h3>{carte.titlu}</h3><p>{carte.descriere || t('description')}</p><button className="text-button" type="button" disabled={openingBook !== null} onClick={() => deschideCarte(carte.id)} aria-label={`${t('view')}: ${carte.titlu}`}>{openingBook === carte.id ? t('opening') : t('view')} <span aria-hidden="true">→</span></button></div>
            </article>
          ))}</div>
        )}
        {!incarca && cartiFiltrate.length === 0 && !eroare && <div className="notice" role="status"><p>{t(carti.length === 0 ? 'emptyCatalog' : 'noResults')}</p>{carti.length > 0 && <button className="text-button" type="button" onClick={resetFilters}>{t('resetFilters')}</button>}</div>}
      </section>
    </main>
  )
}
