import { useEffect, useMemo, useState } from 'react'
import { messageFrom, requestPublicApi } from '../api'

function BookCover({ carte, large = false }) {
  return <div className={`book-cover${large ? ' large-cover' : ''}`} aria-hidden="true">{carte.url_imagine_coperta ? <img src={carte.url_imagine_coperta} alt="" /> : carte.titlu.slice(0, 2).toUpperCase()}</div>
}

export default function PublicCatalog() {
  const [carti, setCarti] = useState([])
  const [carteSelectata, setCarteSelectata] = useState(null)
  const [capitolCitit, setCapitolCitit] = useState(null)
  const [cautare, setCautare] = useState('')
  const [categorieActiva, setCategorieActiva] = useState('Toate')
  const [incarca, setIncarca] = useState(true)
  const [eroare, setEroare] = useState('')

  useEffect(() => {
    requestPublicApi('/carti').then(setCarti).catch((error) => setEroare(messageFrom(error))).finally(() => setIncarca(false))
  }, [])

  const categorii = useMemo(() => ['Toate', ...new Set(carti.flatMap((carte) => carte.categorii))], [carti])
  const cartiFiltrate = useMemo(() => {
    const termen = cautare.trim().toLocaleLowerCase('ro')
    return carti.filter((carte) => (categorieActiva === 'Toate' || carte.categorii.includes(categorieActiva)) && (!termen || `${carte.titlu} ${carte.autor || ''} ${carte.descriere || ''}`.toLocaleLowerCase('ro').includes(termen)))
  }, [carti, cautare, categorieActiva])

  async function deschideCarte(carteId) {
    setEroare('')
    try { setCarteSelectata(await requestPublicApi(`/carti/${carteId}`)); setCapitolCitit(null); window.scrollTo({ top: 0, behavior: 'smooth' }) } catch (error) { setEroare(messageFrom(error)) }
  }

  async function citesteCapitol(capitolId) {
    setEroare('')
    try { setCapitolCitit(await requestPublicApi(`/capitole/${capitolId}/citire`)); window.scrollTo({ top: 0, behavior: 'smooth' }) } catch (error) { setEroare(messageFrom(error)) }
  }

  if (capitolCitit) return <main className="reader-shell"><button className="back-link" onClick={() => setCapitolCitit(null)}>Înapoi la carte</button><article className="reader"><p className="eyebrow">Capitolul {capitolCitit.numar_capitol}</p><h1>{capitolCitit.titlu}</h1><div className="reader-content">{capitolCitit.continut}</div></article></main>

  if (carteSelectata) return <main className="detail-shell"><button className="back-link" onClick={() => setCarteSelectata(null)}>Înapoi la catalog</button>{eroare && <div className="notice error" role="alert">{eroare}</div>}<section className="book-detail"><BookCover carte={carteSelectata} large /><div><p className="eyebrow">{carteSelectata.autor || 'Autor Creator Hub'}</p><h1>{carteSelectata.titlu}</h1><p className="description">{carteSelectata.descriere || 'Descrierea acestei publicații va fi disponibilă în curând.'}</p>{carteSelectata.categorii.length > 0 && <div className="tags">{carteSelectata.categorii.map((categorie) => <span key={categorie}>{categorie}</span>)}</div>}</div></section><section className="chapters" aria-labelledby="chapters-title"><h2 id="chapters-title">Capitole</h2>{carteSelectata.capitole.length === 0 ? <p>Nu există capitole publicate momentan.</p> : <ol>{carteSelectata.capitole.map((capitol) => <li key={capitol.id}><div><strong>{capitol.numar_capitol}. {capitol.titlu}</strong><small>{capitol.este_gratuit ? 'Disponibil pentru guest' : `${capitol.cost_puncte} puncte`}</small></div>{capitol.este_gratuit ? <button className="primary-button" onClick={() => citesteCapitol(capitol.id)}>Citește gratuit</button> : <span className="locked">Acces restricționat</span>}</li>)}</ol>}</section></main>

  return <main><header className="hero-section"><nav><a className="brand" href="/">Creator Hub</a><a className="nav-link" href="#catalog">Explorează catalogul</a></nav><div className="hero-copy"><p className="eyebrow">Platformă pentru creatori și cititori</p><h1>Găsește următoarea poveste pe care vrei să o citești.</h1><p>Răsfoiește catalogul fără cont. O sesiune guest este creată doar când începi un capitol gratuit.</p></div></header><section className="catalog" id="catalog" aria-labelledby="catalog-title"><div className="section-heading"><div><p className="eyebrow">Catalog public</p><h2 id="catalog-title">Ce poți citi acum</h2></div><span>{cartiFiltrate.length} publicații</span></div>{eroare && <div className="notice error" role="alert">{eroare}</div>}<div className="catalog-tools"><label className="search-field">Caută o carte sau un autor<input value={cautare} onChange={(event) => setCautare(event.target.value)} placeholder="De exemplu: mister" type="search" /></label><div className="category-filters" aria-label="Filtrează după categorie">{categorii.map((categorie) => <button className={categorieActiva === categorie ? 'filter-button active' : 'filter-button'} key={categorie} onClick={() => setCategorieActiva(categorie)}>{categorie}</button>)}</div></div>{incarca ? <p className="loading">Se încarcă publicațiile…</p> : <div className="book-grid">{cartiFiltrate.map((carte) => <article className="book-card" key={carte.id}><BookCover carte={carte} /><div className="book-card-content"><p className="author">{carte.autor || 'Autor Creator Hub'}</p><h3>{carte.titlu}</h3><p>{carte.descriere || 'O publicație disponibilă în catalogul Creator Hub.'}</p><button className="text-button" onClick={() => deschideCarte(carte.id)}>Vezi cartea</button></div></article>)}</div>}{!incarca && cartiFiltrate.length === 0 && !eroare && <div className="notice">Nu am găsit publicații pentru filtrele alese.</div>}</section></main>
}
