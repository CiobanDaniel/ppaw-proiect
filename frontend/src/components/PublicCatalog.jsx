import { useEffect, useMemo, useRef, useState } from 'react'
import ChapterContent from '../reader/ChapterContent'
import EpubReader from '../reader/EpubReader'
import ChapterComments from '../reader/ChapterComments'
import { messageFrom, requestJson } from '../api'
import ErrorNotice from '../ErrorNotice'

export default function PublicCatalog({ language, t }) {
  const [carti, setCarti] = useState([])
  const [carteSelectata, setCarteSelectata] = useState(null)
  const [capitolCitit, setCapitolCitit] = useState(null)
  const [incarca, setIncarca] = useState(true)
  const [eroare, setEroare] = useState('')
  const [cautare, setCautare] = useState('')
  const [categorieActiva, setCategorieActiva] = useState('__all__')
  const [libraryMessage, setLibraryMessage] = useState('')
  const [reloadCatalog, setReloadCatalog] = useState(0)
  const [openingBook, setOpeningBook] = useState(null)
  const bookRequest = useRef(0)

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
  }

  useEffect(() => {
    const requestRef = bookRequest
    const syncBookWithUrl = () => {
      const version = ++requestRef.current
      setOpeningBook(null)
      if (window.location.pathname !== '/') return
      const bookId = new URLSearchParams(window.location.search).get('book')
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
    const showCatalog = () => { bookRequest.current++; setOpeningBook(null); setCarteSelectata(null); setCapitolCitit(null); setEroare('') }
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
    return carti.filter((carte) => (categorieActiva === '__all__' || carte.categorii.includes(categorieActiva)) &&
      (!termen || `${carte.titlu} ${carte.autor || ''} ${carte.descriere || ''}`.toLocaleLowerCase(language).includes(termen)))
  }, [carti, cautare, categorieActiva, language])

  async function deschideCarte(carteId) {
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
    setEroare(''); setLibraryMessage('')
    try {
      const response = await fetch(`/api/cont/biblioteca/${carteSelectata.id}`, {
        method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: '{}',
      })
      const data = await response.json().catch(() => null)
      if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : t('libraryError'))
      setLibraryMessage('libraryAdded')
    } catch (error) { setEroare(messageFrom(error)) }
  }

  async function citesteCapitol(capitolId) {
    setEroare('')
    try {
      setCapitolCitit(await requestJson(`/capitole/${capitolId}/citire`))
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } catch (error) {
      setEroare(messageFrom(error))
    }
  }

  async function deblocheazaCapitol(capitol) {
    if (!window.confirm(`${t('unlockConfirm')} ${capitol.cost_puncte} ${t('points')}?`)) return
    setEroare('')
    try {
      const response = await fetch(`/api/v1/capitole/${capitol.id}/deblocare`, {
        method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ cost_puncte: capitol.cost_puncte }),
      })
      const data = await response.json().catch(() => null)
      if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : t('unlockError'))
      window.dispatchEvent(new CustomEvent('creatorhub:points', { detail: data.puncte }))
      await citesteCapitol(capitol.id)
    } catch (error) { setEroare(messageFrom(error)) }
  }

  async function ramburseazaCapitol(capitol) {
    if (!window.confirm(t('refundConfirm'))) return
    setEroare('')
    try {
      const response = await fetch(`/api/v1/capitole/${capitol.id}/rambursare`, {
        method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: '{}',
      })
      const data = await response.json().catch(() => null)
      if (!response.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : t('refundError'))
      window.dispatchEvent(new CustomEvent('creatorhub:points', { detail: data.puncte }))
      setLibraryMessage('refundDone')
    } catch (error) { setEroare(messageFrom(error)) }
  }

  if (capitolCitit) {
    return (
      <main className="reader-shell">
        <button className="back-link" onClick={() => setCapitolCitit(null)}>← {t('backBook')}</button>
        <article className="reader">
          <p className="eyebrow">{t('chapter')} {capitolCitit.numar_capitol}</p>
          <h1>{capitolCitit.titlu}</h1>
          <ChapterContent content={capitolCitit.continut} format={capitolCitit.format_continut} images={capitolCitit.imagini || []} />
          {capitolCitit.are_ebook && <p><a href={`/api/ebookuri/capitol/${capitolCitit.id}?vizualizare=true`} target="_blank" rel="noopener noreferrer">{t('viewPdf')}</a> · <a href={`/api/ebookuri/capitol/${capitolCitit.id}`}>{t('downloadPdf')}</a></p>}
          {capitolCitit.are_video && <video controls preload="metadata" style={{ maxWidth: '100%' }} src={`/api/video/capitol/${capitolCitit.id}`} />}
          {capitolCitit.are_epub && <><p><a href={`/api/epub/capitol/${capitolCitit.id}`}>{t('downloadEpub')}</a></p><EpubReader chapterId={capitolCitit.id} t={t} /></>}
          <ChapterComments chapterId={capitolCitit.id} t={t} />
        </article>
      </main>
    )
  }

  if (carteSelectata) {
    return (
      <main className="detail-shell">
        <button className="back-link" onClick={() => { window.history.pushState({}, '', '/'); setCarteSelectata(null); setEroare('') }}>← {t('backCatalog')}</button>
        <ErrorNotice message={eroare} className="notice error" />
        {libraryMessage && <p role="status">{t(libraryMessage)}</p>}
        <section className="book-detail">
          <div className="book-cover large-cover" aria-hidden="true">
            {carteSelectata.url_imagine_coperta ? <img src={carteSelectata.url_imagine_coperta} alt="" /> : 'CH'}
          </div>
          <div>
            <p className="eyebrow">{carteSelectata.autor || t('author')}</p>
            <h1>{carteSelectata.titlu}</h1>
            <p className="description">{carteSelectata.descriere || t('pending')}</p>
            <button type="button" onClick={adaugaBiblioteca}>{t('libraryAdd')}</button>
            {carteSelectata.categorii.length > 0 && <div className="tags">{carteSelectata.categorii.map((categorie) => <span key={categorie}>{categorie}</span>)}</div>}
          </div>
        </section>
        <section className="chapters" aria-labelledby="chapters-title">
          <h2 id="chapters-title">{t('chapters')}</h2>
          {carteSelectata.capitole.length === 0 ? <p>{t('noChapters')}</p> : (
            <ol>{carteSelectata.capitole.map((capitol) => (
              <li key={capitol.id}>
                <div><strong>{capitol.numar_capitol}. {capitol.titlu}</strong><small>{capitol.este_gratuit ? t('guest') : `${capitol.cost_puncte} ${t('points')}`}</small></div>
                <div><button className="primary-button" onClick={() => citesteCapitol(capitol.id)}>{t('read')}</button>{!capitol.este_gratuit && <><button type="button" onClick={() => deblocheazaCapitol(capitol)}>{t('unlock')}</button><button type="button" onClick={() => ramburseazaCapitol(capitol)}>{t('refund')}</button></>}</div>
              </li>
            ))}</ol>
          )}
        </section>
      </main>
    )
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
        <div className="catalog-tools"><label className="search-field">{t('search')}<input id="catalog-search" type="search" value={cautare} onChange={(event) => setCautare(event.target.value)} placeholder={t('placeholder')} /></label><div className="category-filters" aria-label={t('categories')}>{categorii.map((categorie) => <button key={categorie} type="button" className={categorieActiva === categorie ? 'filter-button active' : 'filter-button'} aria-pressed={categorieActiva === categorie} onClick={() => setCategorieActiva(categorie)}>{categorie === '__all__' ? t('all') : categorie}</button>)}</div></div>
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
