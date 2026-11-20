export const LANGUAGES = {
  ro: 'Română',
  en: 'English',
}

const translations = {
  ro: {
    explore: 'Explorează catalogul', catalog: 'Catalog public', available: 'publicații',
    searchLabel: 'Caută o carte sau un autor', searchPlaceholder: 'De exemplu: mister',
    all: 'Toate', loading: 'Se încarcă publicațiile…', noResults: 'Nu am găsit publicații pentru filtrele alese.',
    viewBook: 'Vezi cartea', backCatalog: 'Înapoi la catalog', backBook: 'Înapoi la carte',
    chapters: 'Capitole', noChapters: 'Nu există capitole publicate momentan.',
    guest: 'Disponibil pentru guest', readFree: 'Citește gratuit', locked: 'Acces restricționat',
    author: 'Autor Creator Hub', bookDescription: 'O publicație disponibilă în catalogul Creator Hub.',
    pendingDescription: 'Descrierea acestei publicații va fi disponibilă în curând.',
    heroTitle: 'Găsește următoarea poveste pe care vrei să o citești.',
    heroText: 'Răsfoiește catalogul fără cont. O sesiune guest este creată doar când începi un capitol gratuit.',
    platform: 'Platformă pentru creatori și cititori', theme: 'Temă', light: 'Deschisă', dark: 'Închisă', language: 'Limbă',
  },
  en: {
    explore: 'Browse catalogue', catalog: 'Public catalogue', available: 'publications',
    searchLabel: 'Search by book or author', searchPlaceholder: 'For example: mystery',
    all: 'All', loading: 'Loading publications…', noResults: 'No publications match the selected filters.',
    viewBook: 'View book', backCatalog: 'Back to catalogue', backBook: 'Back to book',
    chapters: 'Chapters', noChapters: 'There are no published chapters yet.',
    guest: 'Available to guests', readFree: 'Read for free', locked: 'Restricted access',
    author: 'Creator Hub author', bookDescription: 'A publication available in the Creator Hub catalogue.',
    pendingDescription: 'A description for this publication will be available soon.',
    heroTitle: 'Find the next story you want to read.',
    heroText: 'Browse the catalogue without an account. A guest session is created only when you start a free chapter.',
    platform: 'A platform for creators and readers', theme: 'Theme', light: 'Light', dark: 'Dark', language: 'Language',
  },
}

export function translator(language) {
  const messages = translations[language] || translations.ro
  return (key) => messages[key] || translations.ro[key] || key
}
