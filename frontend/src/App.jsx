import { useEffect, useMemo, useRef, useState } from 'react'
import './App.css'
import './workspace.css'
import Account from './account/Account'
import PreferencesControls from './PreferencesControls'
import { translator } from './preferences'
import CategoryManager from './components/CategoryManager'
import PublicCatalog from './components/PublicCatalog'
import { LanguageContext } from './languageContext'

const ADMIN_CATEGORIES_PATH = '/admin/categorii-api'

function NavigationLinks({ path, navigate, t }) {
  const links = [
    { href: '/', label: 'explore', icon: '⌂', active: path === '/' },
    { href: '/studio', label: 'studio', icon: '✎', active: path.startsWith('/studio') },
    { href: '/library', label: 'myLibrary', icon: '▤', active: path === '/library' },
  ]
  return links.map(({ href, label, icon, active }) => <a key={href} className={`sidebar-link ${active ? 'active' : ''}`} aria-current={active ? 'page' : undefined} href={href} onClick={(event) => { if (!event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey && event.button === 0) { event.preventDefault(); navigate(href) } }}><span aria-hidden="true">{icon}</span>{t(label)}</a>)
}


function App() {
  const [language, setLanguage] = useState(() => {
    const saved = window.localStorage.getItem('creator-hub-language')
    return saved === 'en' ? 'en' : 'ro'
  })
  const [theme, setTheme] = useState(() => window.localStorage.getItem('creator-hub-theme') === 'dark' ? 'dark' : 'light')
  const [path, setPath] = useState(() => window.location.pathname)
  const [menuOpen, setMenuOpen] = useState(false)
  const menuButton = useRef(null)
  useEffect(() => {
    const sync = () => { setPath(window.location.pathname); setMenuOpen(false) }
    window.addEventListener('popstate', sync)
    return () => window.removeEventListener('popstate', sync)
  }, [])
  function navigate(destination) {
    const navigation = new Event('creatorhub:before-navigate', { cancelable: true })
    if (!window.dispatchEvent(navigation)) return
    window.history.pushState({}, '', destination)
    if (destination === '/' && path === '/') window.dispatchEvent(new Event('creatorhub:catalog'))
    setPath(window.location.pathname)
    setMenuOpen(false)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
  useEffect(() => {
    document.documentElement.lang = language
    document.documentElement.dataset.theme = theme
    window.localStorage.setItem('creator-hub-language', language)
    document.cookie = `creator_hub_language=${language}; Path=/; SameSite=Lax; Max-Age=31536000`
    window.localStorage.setItem('creator-hub-theme', theme)
  }, [language, theme])
  const t = useMemo(() => translator(language), [language])
  if (window.location.pathname === ADMIN_CATEGORIES_PATH) return <LanguageContext.Provider value={language}><PreferencesControls language={language} setLanguage={setLanguage} theme={theme} setTheme={setTheme} t={t} /><CategoryManager /></LanguageContext.Provider>
  return <LanguageContext.Provider value={language}><div className="app-layout">
    <a className="skip-link" href="#site-content">{t('skipContent')}</a>
    <aside className="site-sidebar" aria-label={t('navigation')}>
      <a className="site-brand" href="/" aria-label="Creator Hub" onClick={(event) => { if (!event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey && event.button === 0) { event.preventDefault(); navigate('/') } }}><span className="brand-mark">C<span>✳</span></span><span>creator<span className="brand-accent">hub</span><small>{t('brandSub')}</small></span></a>
      <p className="sidebar-label">{t('discoverLabel')}</p>
      <nav aria-label={t('navigation')}><NavigationLinks path={path} navigate={navigate} t={t} /></nav>
      <div className="sidebar-note"><span className="sidebar-note-icon">✳</span><strong>{t('sidebarTitle')}</strong><p>{t('sidebarText')}</p></div>
      <div className="sidebar-bottom"><span>© Creator Hub</span><span>{t('platform')}</span></div>
    </aside>
    <div className="site-body">
      <header className="site-header"><button ref={menuButton} className="mobile-menu-toggle" type="button" aria-expanded={menuOpen} aria-controls="mobile-navigation" aria-label={t(menuOpen ? 'closeMenu' : 'openMenu')} onClick={() => setMenuOpen((open) => !open)} onKeyDown={(event) => { if (event.key === 'Escape' && menuOpen) setMenuOpen(false) }}><span aria-hidden="true">{menuOpen ? '×' : '☰'}</span></button><a className="mobile-brand" href="/" onClick={(event) => { event.preventDefault(); navigate('/') }}>creator<span>hub</span></a><span className="header-context">{t('headerContext')}</span>
        <div className="header-actions"><PreferencesControls language={language} setLanguage={setLanguage} theme={theme} setTheme={setTheme} t={t} />
          <a className="account-link" href="/account" onClick={(event) => { event.preventDefault(); navigate('/account') }}>{t('account')} <span aria-hidden="true">↗</span></a></div>
      </header>
      <nav id="mobile-navigation" className="mobile-navigation" aria-label={t('navigation')} hidden={!menuOpen} onKeyDown={(event) => { if (event.key === 'Escape') { setMenuOpen(false); menuButton.current?.focus() } }}><NavigationLinks path={path} navigate={navigate} t={t} /></nav>
      <div id="site-content" tabIndex={-1}>
      <div hidden={path === '/'}><Account page={path} navigate={navigate} t={t} language={language} /></div>
      {path === '/' && <PublicCatalog language={language} t={t} />}
      </div>
      <footer className="site-footer"><span>© {new Date().getFullYear()} creatorhub</span><span>{t('footerText')}</span><a href="/" onClick={(event) => { event.preventDefault(); navigate('/') }}>{t('explore')} ↑</a></footer>
    </div>
  </div></LanguageContext.Provider>
}

export default App
