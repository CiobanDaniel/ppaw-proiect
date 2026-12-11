import { useEffect, useState } from 'react'
import { categoriesRequest, messageFrom } from '../api'
import { useText } from '../languageContext'
import ErrorNotice from '../ErrorNotice'

export default function CategoryManager() {
  const text = useText()
  const [categorii, setCategorii] = useState([])
  const [nume, setNume] = useState('')
  const [descriere, setDescriere] = useState('')
  const [editId, setEditId] = useState(null)
  const [eroare, setEroare] = useState('')
  const [mesaj, setMesaj] = useState('')
  const [incarca, setIncarca] = useState(true)

  const incarcaCategorii = () => {
    setIncarca(true)
    return categoriesRequest('')
      .then(setCategorii)
      .catch((error) => setEroare(messageFrom(error)))
      .finally(() => setIncarca(false))
  }

  useEffect(() => {
    let active = true
    categoriesRequest('')
      .then((date) => { if (active) setCategorii(date) })
      .catch((error) => { if (active) setEroare(messageFrom(error)) })
      .finally(() => { if (active) setIncarca(false) })
    return () => { active = false }
  }, [])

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
      if (editId) {
        await categoriesRequest(`/${editId}`, { method: 'PUT', body: JSON.stringify(payload) })
        setMesaj(['Categoria a fost actualizată.', 'The category was updated.'])
      } else {
        await categoriesRequest('', { method: 'POST', body: JSON.stringify(payload) })
        setMesaj(['Categoria a fost creată.', 'The category was created.'])
      }
      resetForm()
      await incarcaCategorii()
    } catch (error) {
      setEroare(messageFrom(error))
    }
  }

  function editeazaCategorie(categorie) {
    setEditId(categorie.id)
    setNume(categorie.nume)
    setDescriere(categorie.descriere || '')
    setMesaj('')
    setEroare('')
  }

  async function stergeCategorie(categorie) {
    if (!window.confirm(text(`Ștergi categoria „${categorie.nume}”?`, `Delete the category “${categorie.nume}”?`))) return
    setEroare('')
    setMesaj('')
    try {
      await categoriesRequest(`/${categorie.id}`, { method: 'DELETE' })
      if (editId === categorie.id) resetForm()
      setMesaj(['Categoria a fost ștearsă.', 'The category was deleted.'])
      await incarcaCategorii()
    } catch (error) {
      setEroare(messageFrom(error))
    }
  }

  return (
    <main className="admin-api-shell">
      <header className="admin-api-header"><a className="brand" href="/admin">Creator Hub · Admin</a><a href="/">{text('Vezi platforma', 'View platform')}</a></header>
      <div className="admin-api-content">
        <p className="eyebrow">{text('Laborator 8 · frontend + API', 'Lab 8 · frontend + API')}</p>
        <h1>{text('Gestionare categorii', 'Manage categories')}</h1>
        <p className="description">{text('Gestionează categoriile disponibile în catalog.', 'Manage the categories available in the catalogue.')}</p>
        <ErrorNotice message={eroare} className="notice error" />
        {mesaj && <div className="notice" role="status">{text(...mesaj)}</div>}
        <section className="category-manager">
          <form className="category-form" onSubmit={salveazaCategorie}>
            <h2>{editId ? text('Editează categoria', 'Edit category') : text('Categorie nouă', 'New category')}</h2>
            <label>{text('Nume', 'Name')}<input value={nume} onChange={(event) => setNume(event.target.value)} required maxLength="100" /></label>
            <label>{text('Descriere', 'Description')}<textarea value={descriere} onChange={(event) => setDescriere(event.target.value)} rows="4" /></label>
            <div><button className="primary-button" type="submit">{editId ? text('Salvează', 'Save') : text('Creează', 'Create')}</button>{editId && <button className="text-button cancel-button" type="button" onClick={resetForm}>{text('Anulează', 'Cancel')}</button>}</div>
          </form>
          <section className="category-list" aria-labelledby="categories-title">
            <h2 id="categories-title">{text('Categorii existente', 'Existing categories')}</h2>
            {incarca ? <p className="loading">{text('Se încarcă…', 'Loading…')}</p> : <ul>{categorii.map((categorie) => <li key={categorie.id}><div><strong>{categorie.nume}</strong><p>{categorie.descriere || text('Fără descriere', 'No description')}</p></div><div className="category-actions"><button className="text-button" onClick={() => editeazaCategorie(categorie)}>{text('Editează', 'Edit')}</button><button className="danger-button" onClick={() => stergeCategorie(categorie)}>{text('Șterge', 'Delete')}</button></div></li>)}</ul>}
          </section>
        </section>
      </div>
    </main>
  )
}
