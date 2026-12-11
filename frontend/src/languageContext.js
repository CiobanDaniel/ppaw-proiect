import { createContext, useContext } from 'react'

export const LanguageContext = createContext('ro')

export function useText() {
  const language = useContext(LanguageContext)
  return (ro, en) => language === 'en' ? en : ro
}
