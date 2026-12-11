import { useEffect, useState } from 'react'
import './App.css'
import './workspace.css'
import Account from './account/Account'
import PreferencesControls from './PreferencesControls'
import { translator } from './preferences'
import CategoryManager from './components/CategoryManager'
import PublicCatalog from './components/PublicCatalog'
import { LanguageContext } from './languageContext'

const ADMIN_CATEGORIES_PATH = '/admin/categorii-api'

function App() {
  const [language, setLanguage] = useState(() => {
    const saved = window.localStorage.getItem('creator-hub-language')
    return saved === 'en' ? 'en' : 'ro'
  })
  const [theme, setTheme] = useState(() => window.localStorage.getItem('creator-hub-theme') === 'dark' ? 'dark' : 'light')
  const [path, setPath] = useState(() => window.location.pathname)
  useEffect(() => {
    const sync = () => setPath(window.location.pathname)
    window.addEventListener('popstate', sync)
    return () => window.removeEventListener('popstate', sync)
  }, [])
  function navigate(destination) {
    const navigation = new Event('creatorhub:before-navigate', { cancelable: true })
    if (!window.dispatchEvent(navigation)) return
    window.history.pushState({}, '', destination)
    setPath(window.location.pathname)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
  useEffect(() => {
    document.documentElement.lang = language
    document.documentElement.dataset.theme = theme
    window.localStorage.setItem('creator-hub-language', language)
    window.localStorage.setItem('creator-hub-theme', theme)
  }, [language, theme])
  const t = translator(language)
  if (window.location.pathname === ADMIN_CATEGORIES_PATH) return <LanguageContext.Provider value={language}><PreferencesControls language={language} setLanguage={setLanguage} theme={theme} setTheme={setTheme} t={t} /><CategoryManager /></LanguageContext.Provider>
  return <LanguageContext.Provider value={language}><div className="app-layout">
    <aside className="site-sidebar" aria-label={t('navigation')}>
      <a className="site-brand" href="/" aria-label="Creator Hub"><span className="brand-mark">C<span>✳</span></span><span>creator<span className="brand-accent">hub</span><small>{t('brandSub')}</small></span></a>
      <p className="sidebar-label">{t('discoverLabel')}</p>
      <a className={`sidebar-link ${path === '/' ? 'active' : ''}`} href="/" onClick={(event) => { event.preventDefault(); navigate('/') }}><span aria-hidden="true">⌂</span>{t('explore')}</a>
      <a className={`sidebar-link ${path.startsWith('/studio') ? 'active' : ''}`} href="/studio" onClick={(event) => { event.preventDefault(); navigate('/studio') }}><span aria-hidden="true">✎</span>{t('studio')}</a>
      <a className={`sidebar-link ${path === '/library' ? 'active' : ''}`} href="/library" onClick={(event) => { event.preventDefault(); navigate('/library') }}><span aria-hidden="true">▤</span>{t('myLibrary')}</a>
      <div className="sidebar-note"><span className="sidebar-note-icon">✳</span><strong>{t('sidebarTitle')}</strong><p>{t('sidebarText')}</p></div>
      <div className="sidebar-bottom"><span>© Creator Hub</span><span>{t('platform')}</span></div>
    </aside>
    <div className="site-body">
      <header className="site-header"><a className="mobile-brand" href="/">creator<span>hub</span></a><span className="header-context">{t('headerContext')}</span>
        <div className="header-actions"><PreferencesControls language={language} setLanguage={setLanguage} theme={theme} setTheme={setTheme} t={t} />
          <a className="account-link" href="/account" onClick={(event) => { event.preventDefault(); navigate('/account') }}>{t('account')} <span aria-hidden="true">↗</span></a></div>
      </header>
      <div hidden={path === '/'}><Account page={path} navigate={navigate} t={t} language={language} /></div>
      {path === '/' && <PublicCatalog language={language} t={t} />}
      <footer className="site-footer"><span>© 2026 creatorhub</span><span>{t('footerText')}</span><a href="/" onClick={(event) => { event.preventDefault(); navigate('/') }}>{t('explore')} ↑</a></footer>
    </div>
  </div></LanguageContext.Provider>
}

export default App
