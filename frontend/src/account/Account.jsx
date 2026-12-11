import { useEffect, useState } from 'react'
import CreatorStudio from '../studio/CreatorStudio'
import { useText } from '../languageContext'
import ErrorNotice from '../ErrorNotice'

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

export default function Account({ page, navigate, t, language }) {
  const text = useText()
  const [user, setUser] = useState(null)
  const [mode, setMode] = useState(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const [finance, setFinance] = useState(null)
  const [library, setLibrary] = useState(null)
  const [packages, setPackages] = useState(null)
  const [pendingPurchase, setPendingPurchase] = useState(null)
  const [subscriptions, setSubscriptions] = useState(null)
  const [pendingSubscription, setPendingSubscription] = useState(null)
  const userId = user?.id

  useEffect(() => {
    accountRequest('/me').then((data) => setUser(data.utilizator)).catch(() => setError('Sesiunea nu a putut fi verificată.'))
  }, [])

  useEffect(() => {
    if (!userId) return
    let active = true
    const paths = { '/library': '/biblioteca', '/points': '/puncte/pachete', '/subscriptions': '/abonamente', '/finances': '/finante' }
    const setters = { '/library': setLibrary, '/points': setPackages, '/subscriptions': setSubscriptions, '/finances': setFinance }
    if (paths[page]) accountRequest(paths[page]).then((data) => { if (active) setters[page](data) }).catch((err) => { if (active) setError(err.message) })
    return () => { active = false }
  }, [page, userId])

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
      setMessage(['Contul a fost creat. Te poți autentifica.', 'Your account was created. You can sign in.'])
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
      navigate('/account')
      setMessage(['Ai ieșit din cont.', 'You have signed out.'])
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

  async function loadSubscriptions() {
    setError('')
    try { setSubscriptions(await accountRequest('/abonamente')) } catch (err) { setError(err.message) }
  }

  async function activateSubscription(level) {
    if (!window.confirm(text(`Activezi abonamentul SIMULAT ${level.nume}, pentru 30 de zile, la ${level.pret_ron} RON și ${level.puncte} puncte? Nu se procesează bani reali.`, `Activate the SIMULATED ${level.nume} subscription for 30 days at ${level.pret_ron} RON and ${level.puncte} points? No real money is processed.`))) return
    setBusy(true); setError('')
    const pending = pendingSubscription?.id === level.id ? pendingSubscription : { id: level.id, key: crypto.randomUUID() }
    setPendingSubscription(pending)
    try {
      const result = await accountRequest('/abonamente/activare', { method: 'POST', body: JSON.stringify({ id_nivel: level.id, pret_ron: level.pret_ron, cheie: pending.key }) })
      setUser((previous) => previous ? { ...previous, puncte: result.puncte } : previous)
      setPendingSubscription(null); setMessage(['Abonamentul simulat a fost înregistrat.', 'The simulated subscription has been activated.'])
      await loadSubscriptions()
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  async function buyPoints(points, price) {
    if (!window.confirm(text(`Confirmi achiziția SIMULATĂ a ${points} puncte pentru ${price} RON? Nu se procesează bani reali.`, `Confirm the SIMULATED purchase of ${points} points for ${price} RON? No real money is processed.`))) return
    setBusy(true); setError('')
    const pending = pendingPurchase?.points === points ? pendingPurchase : { points, key: crypto.randomUUID() }
    setPendingPurchase(pending)
    try {
      const result = await accountRequest('/puncte/achizitie', { method: 'POST', body: JSON.stringify({ puncte: points, cheie: pending.key }) })
      setUser((previous) => previous ? { ...previous, puncte: result.puncte } : previous)
      setPendingPurchase(null)
      setMessage(result.stare === 'rambursat' ? ['Această comandă a fost rambursată anterior.', 'This order was previously refunded.'] : ['Achiziția simulată a fost înregistrată.', 'The simulated purchase was recorded.'])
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
      setMessage(['Solicitarea a fost înregistrată.', 'Your request has been submitted.'])
      await loadFinance()
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  return <main className="account-page" aria-label={t('account')}>
    <header className="account-page-heading"><p className="eyebrow">CREATOR HUB</p><h1>{t(page.startsWith('/studio') ? 'studio' : ({ '/library': 'myLibrary', '/points': 'pointsPage', '/subscriptions': 'subscriptions', '/finances': 'myFinances' })[page] || 'account')}</h1>{user && <p>{t('hello')}, {user.nume_utilizator} · {user.puncte} {t('points')}</p>}</header>
    {user ? <nav className="account-navigation" aria-label={t('account')}>
      {[['/account', 'account'], ['/studio', 'studio'], ['/library', 'myLibrary'], ['/points', 'pointsPage'], ['/subscriptions', 'subscriptions'], ['/finances', 'myFinances']].map(([href, label]) => <a key={href} href={href} className={page === href ? 'active' : ''} onClick={(event) => { event.preventDefault(); setError(''); setMessage(''); navigate(href) }}>{t(label)}</a>)}
      {user.este_admin && <a href="/admin">{t('administration')}</a>}<button type="button" onClick={logout}>{t('logout')}</button>
    </nav> : <div className="account-actions"><button type="button" onClick={() => { setMode('login'); setError('') }}>{t('login')}</button><button type="button" onClick={() => { setMode('register'); setError('') }}>{t('register')}</button></div>}
    {message && <p role="status">{text(...message)}</p>}
    <ErrorNotice message={error} />
    {!user && !mode && page !== '/account' && <p>{t('loginToContinue')}</p>}
    {user && page === '/account' && <section className="account-overview" aria-label={t('account')}>
      <div className="account-overview-intro"><span className="account-avatar" aria-hidden="true">{user.nume_utilizator.slice(0, 1).toUpperCase()}</span><div><h2>{user.nume_utilizator}</h2><p>{user.email}</p></div></div>
      <div className="account-overview-grid">
        {[['/studio', text('Creează și publică', 'Create and publish'), t('studio')], ['/library', text('Cărțile salvate', 'Your saved books'), t('myLibrary')], ['/points', text('Soldul tău', 'Your balance'), `${user.puncte} ${t('points')}`], ['/finances', text('Urmărește veniturile', 'Track your earnings'), t('myFinances')]].map(([href, hint, title]) => <a href={href} key={href} onClick={(event) => { event.preventDefault(); navigate(href) }}><small>{hint}</small><strong>{title}</strong><span aria-hidden="true">↗</span></a>)}
      </div>
    </section>}
    {user && page.startsWith('/studio') && <CreatorStudio page={page} navigate={navigate} />}
    {user && page === '/subscriptions' && subscriptions && <section className="account-form" aria-label={text('Abonamente simulate', 'Simulated subscriptions')}>
      <h2>{text('Abonamente simulate', 'Simulated subscriptions')}</h2><p>{text('Durată 30 de zile, fără reînnoire automată. Primești 10 puncte pentru fiecare RON simulat; accesul la capitolele cu plată se obține cu puncte. Nu se procesează bani reali.', 'Valid for 30 days, without automatic renewal. You receive 10 points per simulated RON; paid chapters are unlocked with points. No real money is processed.')}</p>
      {subscriptions.activ && <p>{text('Ai un abonament activ până la', 'Your subscription is active until')} {new Date(subscriptions.activ.expira_la).toLocaleDateString(language)}.</p>}
      {subscriptions.niveluri.length ? subscriptions.niveluri.map((level) => <p key={level.id}>{level.nume} · {level.pret_ron} RON · {level.puncte} {t('points')}{' '}
        <button type="button" disabled={busy || Boolean(subscriptions.activ) || (pendingSubscription && pendingSubscription.id !== level.id)} onClick={() => activateSubscription(level)}>{text('Activează simulat', 'Activate simulation')}</button></p>) : <p>{text('Nu sunt abonamente disponibile.', 'No subscriptions are available.')}</p>}
      {pendingSubscription && <p>{text('Reîncearcă același abonament pentru a verifica rezultatul comenzii.', 'Retry the same subscription to check the order result.')}</p>}
    </section>}
    {user && page === '/points' && packages && <section className="account-form" aria-label={text('Pachete simulate', 'Simulated packages')}>
      <h2>{text('Pachete de puncte simulate', 'Simulated point packages')}</h2><p>{text('Aceste achiziții sunt demonstrative și nu procesează bani reali.', 'These purchases are demonstrations and do not process real money.')}</p>
      {packages.map((item) => <p key={item.puncte}>{item.puncte} {t('points')} · {item.pret_ron} RON{' '}
        <button type="button" disabled={busy || (pendingPurchase && pendingPurchase.points !== item.puncte)} onClick={() => buyPoints(item.puncte, item.pret_ron)}>{text('Confirmă achiziția simulată', 'Confirm simulated purchase')}</button></p>)}
      {pendingPurchase && <p>{text('Reîncearcă același pachet pentru a verifica rezultatul comenzii.', 'Retry the same package to check the order result.')}</p>}
    </section>}
    {user && page === '/library' && library && <section className="account-form" aria-label={t('myLibrary')}>
      <h2>{t('myLibrary')}</h2>
      {library.length ? <ul>{library.map((book) => <li key={book.id}>
        <button type="button" onClick={() => { navigate(`/?book=${book.id}`); setLibrary(null) }}>{book.titlu}</button>{' '}
        <button type="button" onClick={() => removeLibraryBook(book.id)}>{text('Elimină', 'Remove')}</button>
      </li>)}</ul> : <p>{text('Nu ai cărți în bibliotecă.', 'Your library is empty.')}</p>}
    </section>}
    {user && page === '/finances' && finance && <div className="account-form">
      <h2>{t('myFinances')}</h2>
      <p>{text('În așteptare', 'Pending')}: {finance.sold.in_asteptare} RON · {text('Disponibil', 'Available')}: {finance.sold.disponibil_pentru_retragere} RON · {text('Rezervat', 'Reserved')}: {finance.sold.rezervat} RON · {text('Plătit', 'Paid')}: {finance.sold.platit} RON</p>
      <p>{text('Verificare retrageri', 'Withdrawal verification')}: {({ neinceputa: text('Neîncepută', 'Not started'), respins: text('Respinsă', 'Rejected'), verificat: text('Verificată', 'Verified'), in_verificare: text('În verificare', 'Under review'), suspendat: text('Suspendată', 'Suspended') })[finance.stare_verificare] || finance.stare_verificare}</p>
      {['neinceputa', 'respins'].includes(finance.stare_verificare) && <button type="button" disabled={busy} onClick={() => financeAction('/finante/verificare')}>{text('Solicită verificarea', 'Request verification')}</button>}
      {finance.stare_verificare === 'verificat' && finance.stare_creator === 'activ' && <form onSubmit={(event) => { event.preventDefault(); financeAction('/finante/retrageri', { suma: new FormData(event.currentTarget).get('suma') }) }}>
        <label>{text('Sumă (minimum 50 RON)', 'Amount (minimum 50 RON)')}<input name="suma" type="number" min="50" step="0.01" required /></label><button type="submit" disabled={busy}>{text('Solicită retragerea', 'Request withdrawal')}</button>
      </form>}
      <h3>{text('Cereri de retragere', 'Withdrawal requests')}</h3>
      {finance.cereri.length ? <ul>{finance.cereri.map((item) => <li key={item.id}>{item.suma} RON — {({ in_asteptare: text('În așteptare', 'Pending'), aprobata: text('Aprobată', 'Approved'), respinsa: text('Respinsă', 'Rejected'), expirata: text('Expirată', 'Expired') })[item.stare] || item.stare}</li>)}</ul> : <p>{text('Nu ai cereri de retragere.', 'You have no withdrawal requests.')}</p>}
    </div>}
    {mode && <form className="account-form" onSubmit={submit}>
      <h2>{mode === 'register' ? t('register') : t('login')}</h2>
      {mode === 'register' ? <><label>{text('Nume utilizator', 'Username')}<input name="nume_utilizator" required maxLength="50" autoComplete="username" /></label><label>Email<input name="email" type="email" required maxLength="100" autoComplete="email" /></label></> :
        <label>{text('Nume utilizator sau email', 'Username or email')}<input name="identificator" required maxLength="100" autoComplete="username" /></label>}
      <label>{text('Parolă', 'Password')}<input name="parola" type="password" required minLength={mode === 'register' ? 10 : 1} maxLength="256" autoComplete={mode === 'register' ? 'new-password' : 'current-password'} /></label>
      <div className="account-actions"><button className="primary-button" type="submit" disabled={busy}>{busy ? text('Se procesează…', 'Processing…') : mode === 'register' ? t('register') : t('login')}</button><button type="button" onClick={() => { setMode(null); setError('') }}>{text('Anulează', 'Cancel')}</button></div>
    </form>}
  </main>
}
