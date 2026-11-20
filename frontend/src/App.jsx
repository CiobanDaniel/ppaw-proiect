import { useEffect, useState } from 'react'
import './App.css'
import CategoryManager from './components/CategoryManager'
import PreferencesControls from './components/PreferencesControls'
import PublicCatalog from './components/PublicCatalog'
import { translator } from './preferences'

function getPreference(key, fallback) { return window.localStorage.getItem(key) || fallback }

function App() {
  const [language, setLanguage] = useState(() => getPreference('creator-hub-language', 'ro'))
  const [theme, setTheme] = useState(() => getPreference('creator-hub-theme', 'light'))
  const t = translator(language)

  useEffect(() => {
    document.documentElement.lang = language
    document.documentElement.dataset.theme = theme
    window.localStorage.setItem('creator-hub-language', language)
    window.localStorage.setItem('creator-hub-theme', theme)
  }, [language, theme])

  const preferences = <PreferencesControls language={language} setLanguage={setLanguage} theme={theme} setTheme={setTheme} t={t} />
  return <>{preferences}{window.location.pathname === '/admin/categorii-api' ? <CategoryManager /> : <PublicCatalog language={language} t={t} />}</>
}

export default App
