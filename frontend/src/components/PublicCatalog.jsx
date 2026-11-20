import { useEffect, useMemo, useState } from 'react'
import { messageFrom, requestPublicApi } from '../api'

function BookCover({ carte, large = false }) {
  return <div className={`book-cover${large ? ' large-cover' : ''}`} aria-hidden="true">{carte.url_imagine_coperta ? <img src={carte.url_imagine_coperta} alt="" /> : carte.titlu.slice(0, 2).toUpperCase()}</div>
}

export default function PublicCatalog({ language, t }) {
  const [carti, setCarti] = useState([])
  const [carteSelectata, setCarteSelectata] = useState(null)
  const [capitolCitit, setCapitolCitit] = useState(null)
  const [cautare, setCautare] = useState('')
  const [categorieActiva, setCategorieActiva] = useState('__all__')
  const [incarca, setIncarca] = useState(true)
  const [eroare, setEroare] = useState('')

  useEffect(() => {
    requestPublicApi('/carti').then(setCarti).catch((error) => setEroare(messageFrom(error))).finally(() => setIncarca(false))
  }, [])

  const categorii = useMemo(() => ['__all__', ...new Set(carti.flatMap((carte) => carte.categorii))], [carti])
  const cartiFiltrate = useMemo(() => {
    const termen = cautare.trim().toLocaleLowerCase(language)
    return carti.filter((carte) => (categorieActiva === '__all__' || carte.categorii.includes(categorieActiva)) && (!termen || `${carte.titlu} ${carte.autor || ''} ${carte.descriere || ''}`.toLocaleLowerCase(language).includes(termen)))
  }, [carti, cautare, categorieActiva, language])

  async function deschideCarte(carteId) {
    setEroare('')
    try { setCarteSelectata(await requestPublicApi(`/carti/${carteId}`)); setCapitolCitit(null); window.scrollTo({ top: 0, behavior: 'smooth' }) } catch (error) { setEroare(messageFrom(error)) }
  }

  async function citesteCapitol(capitolId) {
    setEroare('')
    try { setCapitolCitit(await requestPublicApi(`/capitole/${capitolId}/citire`)); window.scrollTo({ top: 0, behavior: 'smooth' }) } catch (error) { setEroare(messageFrom(error)) }
  }

  if (capitolCitit) return <main className="reader-shell"><button className="back-link" onClick={() => setCapitolCitit(null)}>{t('backBook')}</button><article className="reader"><p className="eyebrow">{t('chapters')} {capitolCitit.numar_capitol}</p><h1>{capitolCitit.titlu}</h1><div className="reader-content">{capitolCitit.continut}</div></article></main>

  if (carteSelectata) return <main className="detail-shell"><button className="back-link" onClick={() => setCarteSelectata(null)}>{t('backCatalog')}</button>{eroare && <div className="notice error" role="alert">{eroare}</div>}<section className="book-detail"><BookCover carte={carteSelectata} large /><div><p className="eyebrow">{carteSelectata.autor || t('author')}</p><h1>{carteSelectata.titlu}</h1><p className="description">{carteSelectata.descriere || t('pendingDescription')}</p>{carteSelectata.categorii.length > 0 && <div className="tags">{carteSelectata.categorii.map((categorie) => <span key={categorie}>{categorie}</span>)}</div>}</div></section><section className="chapters" aria-labelledby="chapters-title"><h2 id="chapters-title">{t('chapters')}</h2>{carteSelectata.capitole.length === 0 ? <p>{t('noChapters')}</p> : <ol>{carteSelectata.capitole.map((capitol) => <li key={capitol.id}><div><strong>{capitol.numar_capitol}. {capitol.titlu}</strong><small>{capitol.este_gratuit ? t('guest') : `${capitol.cost_puncte} puncte`}</small></div>{capitol.este_gratuit ? <button className="primary-button" onClick={() => citesteCapitol(capitol.id)}>{t('readFree')}</button> : <span className="locked">{t('locked')}</span>}</li>)}</ol>}</section></main>

  return <main><header className="hero-section"><nav><a className="brand" href="/">Creator Hub</a><a className="nav-link" href="#catalog">{t('explore')}</a></nav><div className="hero-copy"><p className="eyebrow">{t('platform')}</p><h1>{t('heroTitle')}</h1><p>{t('heroText')}</p></div></header><section className="catalog" id="catalog" aria-labelledby="catalog-title"><div className="section-heading"><div><p className="eyebrow">{t('catalog')}</p><h2 id="catalog-title">{t('explore')}</h2></div><span>{cartiFiltrate.length} {t('available')}</span></div>{eroare && <div className="notice error" role="alert">{eroare}</div>}<div className="catalog-tools"><label className="search-field">{t('searchLabel')}<input value={cautare} onChange={(event) => setCautare(event.target.value)} placeholder={t('searchPlaceholder')} type="search" /></label><div className="category-filters" aria-label={t('catalog')}>{categorii.map((categorie) => <button className={categorieActiva === categorie ? 'filter-button active' : 'filter-button'} key={categorie} onClick={() => setCategorieActiva(categorie)}>{categorie === '__all__' ? t('all') : categorie}</button>)}</div></div>{incarca ? <p className="loading">{t('loading')}</p> : <div className="book-grid">{cartiFiltrate.map((carte) => <article className="book-card" key={carte.id}><BookCover carte={carte} /><div className="book-card-content"><p className="author">{carte.autor || t('author')}</p><h3>{carte.titlu}</h3><p>{carte.descriere || t('bookDescription')}</p><button className="text-button" onClick={() => deschideCarte(carte.id)}>{t('viewBook')}</button></div></article>)}</div>}{!incarca && cartiFiltrate.length === 0 && !eroare && <div className="notice">{t('noResults')}</div>}</section></main>
}
