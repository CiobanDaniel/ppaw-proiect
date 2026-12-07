import { useEffect, useState } from 'react'
import './App.css'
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
  return <><PreferencesControls language={language} setLanguage={setLanguage} theme={theme} setTheme={setTheme} t={t} />{window.location.pathname === ADMIN_CATEGORIES_PATH ? <CategoryManager /> : <><Account /><PublicCatalog language={language} t={t} /></>}</>
}

export default App
