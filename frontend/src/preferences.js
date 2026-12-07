export const LANGUAGES = { ro: 'Română', en: 'English' }

const messages = {
  ro: {
    language: 'Limbă', theme: 'Temă', dark: 'Închisă', light: 'Deschisă',
    catalog: 'Catalog public', available: 'publicații', search: 'Caută o carte sau un autor',
    placeholder: 'De exemplu: mister', all: 'Toate', loading: 'Se încarcă publicațiile…',
    noResults: 'Nu am găsit publicații pentru filtrele alese.', view: 'Vezi cartea',
    backCatalog: 'Înapoi la catalog', backBook: 'Înapoi la carte', chapters: 'Capitole',
    chapter: 'Capitolul', noChapters: 'Nu există capitole publicate momentan.',
    guest: 'Disponibil pentru guest', read: 'Citește', locked: 'Acces restricționat',
    unlock: 'Deblochează cu puncte', unlockConfirm: 'Deblochezi acest capitol pentru', unlockError: 'Capitolul nu a putut fi deblocat.',
    viewPdf: 'Deschide PDF-ul în browser',
    downloadEpub: 'Descarcă ebook-ul EPUB',
    libraryAdd: 'Adaugă în bibliotecă', libraryAdded: 'Cartea este în biblioteca ta.', libraryError: 'Cartea nu a putut fi adăugată.',
    author: 'Autor Creator Hub', description: 'O publicație disponibilă în catalogul Creator Hub.',
    pending: 'Descrierea acestei publicații va fi disponibilă în curând.',
    title: 'Descoperă povești create pentru tine.', platform: 'Platformă pentru creatori și cititori',
    intro: 'Poți explora gratuit capitolele publicate. O sesiune de guest este creată când începi să citești.',
    browse: 'Ce poți citi acum', categories: 'Categorii', points: 'puncte', tagline: 'Lectură pentru orice moment', downloadPdf: 'Descarcă ebook-ul PDF',
  },
  en: {
    language: 'Language', theme: 'Theme', dark: 'Dark', light: 'Light',
    catalog: 'Public catalogue', available: 'publications', search: 'Search for a book or author',
    placeholder: 'For example: mystery', all: 'All', loading: 'Loading publications…',
    noResults: 'No publications match the selected filters.', view: 'View book',
    backCatalog: 'Back to catalogue', backBook: 'Back to book', chapters: 'Chapters',
    chapter: 'Chapter', noChapters: 'There are no published chapters yet.',
    guest: 'Available to guests', read: 'Read', locked: 'Restricted access',
    unlock: 'Unlock with points', unlockConfirm: 'Unlock this chapter for', unlockError: 'The chapter could not be unlocked.',
    viewPdf: 'Open PDF in browser',
    downloadEpub: 'Download EPUB ebook',
    libraryAdd: 'Add to library', libraryAdded: 'The book is in your library.', libraryError: 'The book could not be added.',
    author: 'Creator Hub author', description: 'A publication in the Creator Hub catalogue.',
    pending: 'A description for this publication will be available soon.',
    title: 'Discover stories made for you.', platform: 'A platform for creators and readers',
    intro: 'Explore free published chapters. A guest session is created when you start reading.',
    browse: 'What you can read now', categories: 'Categories', points: 'points', tagline: 'Reading for every moment', downloadPdf: 'Download PDF ebook',
  },
}

export function translator(language) {
  const selected = messages[language] || messages.ro
  return (key) => selected[key] || messages.ro[key] || key
}
