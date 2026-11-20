import { LANGUAGES } from '../preferences'

export default function PreferencesControls({ language, setLanguage, theme, setTheme, t }) {
  return <div className="preferences-controls" aria-label="Preferințe interfață">
    <label>{t('language')}<select value={language} onChange={(event) => setLanguage(event.target.value)}>{Object.entries(LANGUAGES).map(([code, label]) => <option key={code} value={code}>{label}</option>)}</select></label>
    <button type="button" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')} aria-pressed={theme === 'dark'}>{t('theme')}: {theme === 'dark' ? t('dark') : t('light')}</button>
  </div>
}
