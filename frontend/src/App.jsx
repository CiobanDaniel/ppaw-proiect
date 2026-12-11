import { useEffect, useState } from 'react'
import './App.css'
import './workspace.css'
import Account from './Account'
import PreferencesControls from './PreferencesControls'
import { translator } from './preferences'
import CategoryManager from './components/CategoryManager'
import PublicCatalog from './components/PublicCatalog'

const ADMIN_CATEGORIES_PATH = '/admin/categorii-api'

function App() {
  const [language, setLanguage] = useState(() => {
    const saved = window.localStorage.getItem('creator-hub-language')
    return saved === 'en' ? 'en' : 'ro'
  })
  const [theme, setTheme] = useState(() => window.localStorage.getItem('creator-hub-theme') === 'dark' ? 'dark' : 'light')
  useEffect(() => {
    document.documentElement.lang = language
    document.documentElement.dataset.theme = theme
    window.localStorage.setItem('creator-hub-language', language)
    window.localStorage.setItem('creator-hub-theme', theme)
  }, [language, theme])
  const t = translator(language)
  if (window.location.pathname === ADMIN_CATEGORIES_PATH) return <><PreferencesControls language={language} setLanguage={setLanguage} theme={theme} setTheme={setTheme} t={t} /><CategoryManager /></>
  return <div className="app-layout">
    <aside className="site-sidebar" aria-label={t('navigation')}>
      <a className="site-brand" href="/" aria-label="Creator Hub"><span className="brand-mark">C<span>✳</span></span><span>creator<span className="brand-accent">hub</span><small>{t('brandSub')}</small></span></a>
      <p className="sidebar-label">{t('discoverLabel')}</p>
      <a className="sidebar-link active" href="#catalog" onClick={() => window.dispatchEvent(new Event('creatorhub:catalog'))}><span aria-hidden="true">⌂</span>{t('explore')}</a>
      <a className="sidebar-link" href="#catalog" onClick={() => window.dispatchEvent(new Event('creatorhub:search'))}><span aria-hidden="true">⌕</span>{t('searchShort')}</a>
      <div className="sidebar-note"><span className="sidebar-note-icon">✳</span><strong>{t('sidebarTitle')}</strong><p>{t('sidebarText')}</p></div>
      <div className="sidebar-bottom"><span>© Creator Hub</span><span>{t('platform')}</span></div>
    </aside>
    <div className="site-body">
      <header className="site-header"><a className="mobile-brand" href="/">creator<span>hub</span></a><span className="header-context">{t('headerContext')}</span>
        <div className="header-actions"><PreferencesControls language={language} setLanguage={setLanguage} theme={theme} setTheme={setTheme} t={t} />
          <details className="account-menu"><summary>{t('account')} <span aria-hidden="true">⌄</span></summary><Account /></details></div>
      </header>
      <PublicCatalog language={language} t={t} />
      <footer className="site-footer"><span>© 2026 creatorhub</span><span>{t('footerText')}</span><a href="#catalog" onClick={() => window.dispatchEvent(new Event('creatorhub:catalog'))}>{t('explore')} ↑</a></footer>
    </div>
  </div>
}

export default App
