import { useContext } from 'react'
import { LanguageContext } from './languageContext'
import { localizeError } from './errorMessages'

export default function ErrorNotice({ message, className }) {
  const language = useContext(LanguageContext)
  return message ? <p className={className} role="alert">{localizeError(message, language)}</p> : null
}
