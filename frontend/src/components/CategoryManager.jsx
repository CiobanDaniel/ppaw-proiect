import { useEffect, useState } from 'react'
import { messageFrom, requestCategories } from '../api'

export default function CategoryManager() {
  const [categorii, setCategorii] = useState([])
  const [nume, setNume] = useState('')
  const [descriere, setDescriere] = useState('')
  const [editId, setEditId] = useState(null)
  const [eroare, setEroare] = useState('')
  const [mesaj, setMesaj] = useState('')
  const [incarca, setIncarca] = useState(true)

  const incarcaCategorii = () => requestCategories('')
    .then(setCategorii)
    .catch((error) => setEroare(messageFrom(error)))
    .finally(() => setIncarca(false))

  useEffect(() => { incarcaCategorii() }, [])

  function resetForm() {
    setEditId(null)
    setNume('')
    setDescriere('')
  }

  async function salveazaCategorie(event) {
    event.preventDefault()
    setEroare('')
    setMesaj('')
    try {
      const payload = { nume, descriere: descriere || null }
      await requestCategories(editId ? `/${editId}` : '', {
        method: editId ? 'PUT' : 'POST', body: JSON.stringify(payload),
      })
      setMesaj(editId ? 'Categoria a fost actualizată.' : 'Categoria a fost creată.')
      resetForm()
      setIncarca(true)
      await incarcaCategorii()
    } catch (error) {
      setEroare(messageFrom(error))
    }
  }

  async function stergeCategorie(categorie) {
    if (!window.confirm(`Ștergi categoria „${categorie.nume}”?`)) return
    setEroare('')
    setMesaj('')
    try {
      await requestCategories(`/${categorie.id}`, { method: 'DELETE' })
      if (editId === categorie.id) resetForm()
      setMesaj('Categoria a fost ștearsă.')
      setIncarca(true)
      await incarcaCategorii()
    } catch (error) {
      setEroare(messageFrom(error))
    }
  }

  return (
    <main className="admin-api-shell">
      <header className="admin-api-header"><a className="brand" href="/admin">Creator Hub · Admin</a><a href="/">Vezi platforma</a></header>
      <div className="admin-api-content">
        <p className="eyebrow">Laborator 8 · frontend + API</p><h1>Gestionare categorii</h1>
        <p className="description">Acest ecran React consumă direct endpointurile REST pentru categorii.</p>
        {eroare && <div className="notice error" role="alert">{eroare}</div>}
        {mesaj && <div className="notice" role="status">{mesaj}</div>}
        <section className="category-manager">
          <form className="category-form" onSubmit={salveazaCategorie}>
            <h2>{editId ? 'Editează categoria' : 'Categorie nouă'}</h2>
            <label>Nume<input value={nume} onChange={(event) => setNume(event.target.value)} required maxLength="100" /></label>
            <label>Descriere<textarea value={descriere} onChange={(event) => setDescriere(event.target.value)} rows="4" /></label>
            <div><button className="primary-button" type="submit">{editId ? 'Salvează' : 'Creează'}</button>{editId && <button className="text-button cancel-button" type="button" onClick={resetForm}>Anulează</button>}</div>
          </form>
          <section className="category-list" aria-labelledby="categories-title">
            <h2 id="categories-title">Categorii existente</h2>
            {incarca ? <p className="loading">Se încarcă…</p> : <ul>{categorii.map((categorie) => <li key={categorie.id}><div><strong>{categorie.nume}</strong><p>{categorie.descriere || 'Fără descriere'}</p></div><div className="category-actions"><button className="text-button" onClick={() => { setEditId(categorie.id); setNume(categorie.nume); setDescriere(categorie.descriere || '') }}>Editează</button><button className="danger-button" onClick={() => stergeCategorie(categorie)}>Șterge</button></div></li>)}</ul>}
          </section>
        </section>
      </div>
    </main>
  )
}
