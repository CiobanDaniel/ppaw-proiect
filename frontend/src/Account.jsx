import { useEffect, useState } from 'react'
import CreatorStudio from './CreatorStudio'

async function accountRequest(path, options = {}) {
  const response = await fetch(`/api/cont${path}`, {
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Verifică datele introduse.')
  return data
}

export default function Account() {
  const [user, setUser] = useState(null)
  const [mode, setMode] = useState(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const [finance, setFinance] = useState(null)
  const [showStudio, setShowStudio] = useState(false)
  const [library, setLibrary] = useState(null)
  const [packages, setPackages] = useState(null)
  const [pendingPurchase, setPendingPurchase] = useState(null)
  const [subscriptions, setSubscriptions] = useState(null)
  const [pendingSubscription, setPendingSubscription] = useState(null)

  useEffect(() => {
    accountRequest('/me').then((data) => setUser(data.utilizator)).catch(() => setError('Sesiunea nu a putut fi verificată.'))
  }, [])

  useEffect(() => {
    const updatePoints = (event) => setUser((previous) => previous ? { ...previous, puncte: event.detail } : previous)
    window.addEventListener('creatorhub:points', updatePoints)
    return () => window.removeEventListener('creatorhub:points', updatePoints)
  }, [])

  async function submit(event) {
    event.preventDefault()
    setError('')
    setMessage('')
    setBusy(true)
    const form = Object.fromEntries(new FormData(event.currentTarget))
    try {
      const data = await accountRequest(mode === 'register' ? '/inregistrare' : '/login', {
        method: 'POST', body: JSON.stringify(form),
      })
      if (mode === 'register') {
        setMessage(data.mesaj)
        setMode('login')
      } else {
        setUser(data.utilizator)
        setMode(null)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function logout() {
    setError('')
    try {
      await accountRequest('/logout', { method: 'POST' })
      setUser(null)
      setFinance(null)
    setLibrary(null)
    setPackages(null)
    setPendingPurchase(null)
    setSubscriptions(null)
    setPendingSubscription(null)
      setShowStudio(false)
      setMessage('Ai ieșit din cont.')
    } catch (err) {
      setError(err.message)
    }
  }

  async function loadFinance() {
    setError('')
    try { setFinance(await accountRequest('/finante')) } catch (err) { setError(err.message) }
  }

  async function loadLibrary() {
    setError('')
    try { setLibrary(await accountRequest('/biblioteca')) } catch (err) { setError(err.message) }
  }

  async function loadPackages() {
    setError('')
    try { setPackages(await accountRequest('/puncte/pachete')) } catch (err) { setError(err.message) }
  }

  async function loadSubscriptions() {
    setError('')
    try { setSubscriptions(await accountRequest('/abonamente')) } catch (err) { setError(err.message) }
  }

  async function activateSubscription(level) {
    if (!window.confirm(`Activezi abonamentul SIMULAT ${level.nume}, pentru 30 de zile, la ${level.pret_ron} RON și ${level.puncte} puncte? Nu se procesează bani reali.`)) return
    setBusy(true); setError('')
    const pending = pendingSubscription?.id === level.id ? pendingSubscription : { id: level.id, key: crypto.randomUUID() }
    setPendingSubscription(pending)
    try {
      const result = await accountRequest('/abonamente/activare', { method: 'POST', body: JSON.stringify({ id_nivel: level.id, pret_ron: level.pret_ron, cheie: pending.key }) })
      setUser((previous) => previous ? { ...previous, puncte: result.puncte } : previous)
      setPendingSubscription(null); setMessage('Abonamentul simulat a fost înregistrat.')
      await loadSubscriptions()
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  async function buyPoints(points, price) {
    if (!window.confirm(`Confirmi achiziția SIMULATĂ a ${points} puncte pentru ${price} RON? Nu se procesează bani reali.`)) return
    setBusy(true); setError('')
    const pending = pendingPurchase?.points === points ? pendingPurchase : { points, key: crypto.randomUUID() }
    setPendingPurchase(pending)
    try {
      const result = await accountRequest('/puncte/achizitie', { method: 'POST', body: JSON.stringify({ puncte: points, cheie: pending.key }) })
      setUser((previous) => previous ? { ...previous, puncte: result.puncte } : previous)
      setPendingPurchase(null)
      setMessage(result.stare === 'rambursat' ? 'Această comandă a fost rambursată anterior.' : 'Achiziția simulată a fost înregistrată.')
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  async function removeLibraryBook(id) {
    setError('')
    try {
      await accountRequest(`/biblioteca/${id}/eliminare`, { method: 'POST', body: '{}' })
      await loadLibrary()
    } catch (err) { setError(err.message) }
  }

  async function financeAction(path, body = {}) {
    setError('')
    setBusy(true)
    try {
      await accountRequest(path, { method: 'POST', body: JSON.stringify(body) })
      setMessage('Solicitarea a fost înregistrată.')
      await loadFinance()
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  return <section className="account-bar" aria-label="Contul meu">
    {user ? <div className="account-actions"><span>Salut, {user.nume_utilizator} · {user.puncte} puncte</span><button type="button" onClick={loadPackages}>Puncte simulate</button><button type="button" onClick={loadSubscriptions}>Abonamente</button><button type="button" onClick={() => setShowStudio((open) => !open)}>Studioul meu</button><button type="button" onClick={loadLibrary}>Biblioteca mea</button><button type="button" onClick={loadFinance}>Veniturile mele</button>{user.este_admin && <a href="/admin">Administrare</a>}<button type="button" onClick={logout}>Ieșire</button></div> :
      <div className="account-actions"><button type="button" onClick={() => { setMode('login'); setError('') }}>Autentificare</button><button type="button" onClick={() => { setMode('register'); setError('') }}>Creează cont</button></div>}
    {message && <p role="status">{message}</p>}
    {error && <p role="alert">{error}</p>}
    {user && showStudio && <CreatorStudio />}
    {user && subscriptions && <section className="account-form" aria-label="Abonamente simulate">
      <h2>Abonamente simulate</h2><p>Durată 30 de zile, fără reînnoire automată. Primești 10 puncte pentru fiecare RON simulat; accesul la capitolele cu plată se obține cu puncte. Nu se procesează bani reali.</p>
      {subscriptions.activ && <p>Ai un abonament activ până la {new Date(subscriptions.activ.expira_la).toLocaleDateString()}.</p>}
      {subscriptions.niveluri.length ? subscriptions.niveluri.map((level) => <p key={level.id}>{level.nume} · {level.pret_ron} RON · {level.puncte} puncte{' '}
        <button type="button" disabled={busy || Boolean(subscriptions.activ) || (pendingSubscription && pendingSubscription.id !== level.id)} onClick={() => activateSubscription(level)}>Activează simulat</button></p>) : <p>Nu sunt abonamente disponibile.</p>}
      {pendingSubscription && <p>Reîncearcă același abonament pentru a verifica rezultatul comenzii.</p>}
      <button type="button" onClick={() => setSubscriptions(null)}>Închide</button>
    </section>}
    {user && packages && <section className="account-form" aria-label="Pachete simulate">
      <h2>Pachete de puncte simulate</h2><p>Aceste achiziții sunt demonstrative și nu procesează bani reali.</p>
      {packages.map((item) => <p key={item.puncte}>{item.puncte} puncte · {item.pret_ron} RON{' '}
        <button type="button" disabled={busy || (pendingPurchase && pendingPurchase.points !== item.puncte)} onClick={() => buyPoints(item.puncte, item.pret_ron)}>Confirmă achiziția simulată</button></p>)}
      {pendingPurchase && <p>Reîncearcă același pachet pentru a verifica rezultatul comenzii.</p>}
      <button type="button" onClick={() => setPackages(null)}>Închide</button>
    </section>}
    {user && library && <section className="account-form" aria-label="Biblioteca mea">
      <h2>Biblioteca mea</h2>
      {library.length ? <ul>{library.map((book) => <li key={book.id}>
        <button type="button" onClick={() => { window.dispatchEvent(new CustomEvent('creatorhub:openbook', { detail: book.id })); setLibrary(null) }}>{book.titlu}</button>{' '}
        <button type="button" onClick={() => removeLibraryBook(book.id)}>Elimină</button>
      </li>)}</ul> : <p>Nu ai cărți în bibliotecă.</p>}
      <button type="button" onClick={() => setLibrary(null)}>Închide</button>
    </section>}
    {finance && <div className="account-form">
      <h2>Veniturile mele</h2>
      <p>În așteptare: {finance.sold.in_asteptare} RON · Disponibil: {finance.sold.disponibil_pentru_retragere} RON · Rezervat: {finance.sold.rezervat} RON · Plătit: {finance.sold.platit} RON</p>
      <p>Verificare retrageri: {finance.stare_verificare}</p>
      {['neinceputa', 'respins'].includes(finance.stare_verificare) && <button type="button" disabled={busy} onClick={() => financeAction('/finante/verificare')}>Solicită verificarea</button>}
      {finance.stare_verificare === 'verificat' && finance.stare_creator === 'activ' && <form onSubmit={(event) => { event.preventDefault(); financeAction('/finante/retrageri', { suma: new FormData(event.currentTarget).get('suma') }) }}>
        <label>Sumă (minimum 50 RON)<input name="suma" type="number" min="50" step="0.01" required /></label><button type="submit" disabled={busy}>Solicită retragerea</button>
      </form>}
      <h3>Cereri de retragere</h3>
      {finance.cereri.length ? <ul>{finance.cereri.map((item) => <li key={item.id}>{item.suma} RON — {item.stare}</li>)}</ul> : <p>Nu ai cereri de retragere.</p>}
      <button type="button" onClick={() => setFinance(null)}>Închide</button>
    </div>}
    {mode && <form className="account-form" onSubmit={submit}>
      <h2>{mode === 'register' ? 'Creează cont' : 'Autentificare'}</h2>
      {mode === 'register' ? <><label>Nume utilizator<input name="nume_utilizator" required maxLength="50" autoComplete="username" /></label><label>Email<input name="email" type="email" required maxLength="100" autoComplete="email" /></label></> :
        <label>Nume utilizator sau email<input name="identificator" required maxLength="100" autoComplete="username" /></label>}
      <label>Parolă<input name="parola" type="password" required minLength={mode === 'register' ? 10 : 1} maxLength="256" autoComplete={mode === 'register' ? 'new-password' : 'current-password'} /></label>
      <div className="account-actions"><button className="primary-button" type="submit" disabled={busy}>{busy ? 'Se procesează…' : mode === 'register' ? 'Creează cont' : 'Intră în cont'}</button><button type="button" onClick={() => { setMode(null); setError('') }}>Anulează</button></div>
    </form>}
  </section>
}
