export const LANGUAGES = { ro: 'Română', en: 'English' }

const messages = {
  ro: {
    language: 'Limbă', theme: 'Temă', dark: 'Închisă', light: 'Deschisă', preferences: 'Preferințe interfață',
    skipContent: 'Sari la conținut', openMenu: 'Deschide meniul', closeMenu: 'Închide meniul', navigation: 'Navigare', brandSub: 'Povești care te găsesc', discoverLabel: 'DESCOPERĂ', explore: 'Explorează', searchShort: 'Caută', sidebarTitle: 'Un loc pentru povești', sidebarText: 'Descoperă creații noi sau dă viață propriilor idei.', headerContext: 'Spațiul tău pentru povești', account: 'Contul meu', footerText: 'Creat pentru cititori și creatori.', featured: 'DE DESCOPERIT', featuredIntro: 'O lume de povești, într-un singur loc.', featuredDesc: 'Explorează lucrări originale și găsește următoarea ta lectură.', exploreCatalog: 'Explorează catalogul', sectionSubtitle: 'Descoperă povești și creatori din comunitate.',
    studio: 'Studioul meu', myLibrary: 'Biblioteca mea', pointsPage: 'Puncte simulate', subscriptions: 'Abonamente', myFinances: 'Veniturile mele', hello: 'Salut', administration: 'Administrare', logout: 'Ieșire', login: 'Autentificare', register: 'Creează cont', loginToContinue: 'Autentifică-te pentru a accesa această pagină.',
    sortBy: 'Sortează după', sortRecent: 'Ordinea implicită', sortTitle: 'Titlu A–Z', catalog: 'Catalog public', available: 'publicații', search: 'Caută o carte sau un autor',
    placeholder: 'De exemplu: mister', all: 'Toate', loading: 'Se încarcă publicațiile…',
    noResults: 'Nu am găsit publicații pentru filtrele alese.', emptyCatalog: 'Nu există încă publicații în catalog.', resetFilters: 'Șterge filtrele', retry: 'Încearcă din nou', opening: 'Se deschide…', view: 'Vezi cartea',
    backCatalog: 'Înapoi la catalog', backBook: 'Înapoi la carte', chapters: 'Capitole',
    chapterNavigation: 'Navigare între capitole', previousChapter: 'Capitolul anterior', nextChapter: 'Capitolul următor', loadingChapter: 'Se încarcă capitolul…', chapterVideo: 'Video capitol', chapter: 'Capitolul', noChapters: 'Nu există capitole publicate momentan.',
    processing: 'Se procesează…', paidChapter: 'Capitol cu puncte', guest: 'Disponibil pentru guest', read: 'Citește', locked: 'Acces restricționat',
    unlock: 'Deblochează cu puncte', unlockConfirm: 'Deblochezi acest capitol pentru', unlockError: 'Capitolul nu a putut fi deblocat.',
    refund: 'Rambursează', refundConfirm: 'Rambursezi această deblocare? Accesul va fi eliminat și punctele returnate.', refundError: 'Rambursarea nu a putut fi efectuată.', refundDone: 'Punctele au fost returnate și accesul a fost eliminat.',
    viewPdf: 'Deschide PDF-ul în browser',
    downloadEpub: 'Descarcă ebook-ul EPUB',
    epubOpen: 'Citește EPUB în browser', epubError: 'EPUB-ul nu a putut fi deschis.', epubTextOnly: 'Cititorul afișează textul; descarcă EPUB-ul pentru formatare și imagini.', previous: 'Anterior', next: 'Următor', close: 'Închide',
    loadingComments: 'Se încarcă comentariile…', loadingEpub: 'Se deschide EPUB-ul…', comments: 'Comentarii', commentsError: 'Comentariile nu au putut fi încărcate sau modificate.', commentWrite: 'Comentariul tău', commentSend: 'Publică', commentLogin: 'Autentifică-te pentru a comenta.', noComments: 'Nu există comentarii.', commentDelete: 'Șterge', commentDeleteConfirm: 'Ștergi comentariul tău?',
    libraryAdd: 'Adaugă în bibliotecă', libraryAdded: 'Cartea este în biblioteca ta.', libraryError: 'Cartea nu a putut fi adăugată.',
    author: 'Autor Creator Hub', description: 'O publicație disponibilă în catalogul Creator Hub.',
    pending: 'Descrierea acestei publicații va fi disponibilă în curând.',
    title: 'Descoperă povești create pentru tine.', platform: 'Platformă pentru creatori și cititori',
    intro: 'Poți explora gratuit capitolele publicate. O sesiune de guest este creată când începi să citești.',
    browse: 'Ce poți citi acum', categories: 'Categorii', points: 'puncte', tagline: 'Lectură pentru orice moment', downloadPdf: 'Descarcă ebook-ul PDF',
  },
  en: {
    language: 'Language', theme: 'Theme', dark: 'Dark', light: 'Light', preferences: 'Interface preferences',
    skipContent: 'Skip to content', openMenu: 'Open menu', closeMenu: 'Close menu', navigation: 'Navigation', brandSub: 'Stories that find you', discoverLabel: 'DISCOVER', explore: 'Explore', searchShort: 'Search', sidebarTitle: 'A place for stories', sidebarText: 'Discover something new or bring your own ideas to life.', headerContext: 'Your space for stories', account: 'My account', footerText: 'Made for readers and creators.', featured: 'DISCOVER SOMETHING NEW', featuredIntro: 'A world of stories, all in one place.', featuredDesc: 'Explore original work and find your next great read.', exploreCatalog: 'Explore the catalogue', sectionSubtitle: 'Discover stories and creators from the community.',
    studio: 'Creator studio', myLibrary: 'My library', pointsPage: 'Simulated points', subscriptions: 'Subscriptions', myFinances: 'My earnings', hello: 'Hello', administration: 'Administration', logout: 'Sign out', login: 'Sign in', register: 'Create account', loginToContinue: 'Sign in to access this page.',
    sortBy: 'Sort by', sortRecent: 'Default order', sortTitle: 'Title A–Z', catalog: 'Public catalogue', available: 'publications', search: 'Search for a book or author',
    placeholder: 'For example: mystery', all: 'All', loading: 'Loading publications…',
    noResults: 'No publications match the selected filters.', emptyCatalog: 'There are no publications in the catalogue yet.', resetFilters: 'Clear filters', retry: 'Try again', opening: 'Opening…', view: 'View book',
    backCatalog: 'Back to catalogue', backBook: 'Back to book', chapters: 'Chapters',
    chapterNavigation: 'Chapter navigation', previousChapter: 'Previous chapter', nextChapter: 'Next chapter', loadingChapter: 'Loading chapter…', chapterVideo: 'Chapter video', chapter: 'Chapter', noChapters: 'There are no published chapters yet.',
    processing: 'Processing…', paidChapter: 'Points required', guest: 'Available to guests', read: 'Read', locked: 'Restricted access',
    unlock: 'Unlock with points', unlockConfirm: 'Unlock this chapter for', unlockError: 'The chapter could not be unlocked.',
    refund: 'Refund', refundConfirm: 'Refund this unlock? Access will be removed and points returned.', refundError: 'The refund could not be completed.', refundDone: 'Points were returned and access was removed.',
    viewPdf: 'Open PDF in browser',
    downloadEpub: 'Download EPUB ebook',
    epubOpen: 'Read EPUB in browser', epubError: 'The EPUB could not be opened.', epubTextOnly: 'The reader displays text; download the EPUB for formatting and images.', previous: 'Previous', next: 'Next', close: 'Close',
    loadingComments: 'Loading comments…', loadingEpub: 'Opening EPUB…', comments: 'Comments', commentsError: 'Comments could not be loaded or changed.', commentWrite: 'Your comment', commentSend: 'Post', commentLogin: 'Sign in to comment.', noComments: 'There are no comments.', commentDelete: 'Delete', commentDeleteConfirm: 'Delete your comment?',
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

export function isEnglishInterfaceMessage(message) {
  return Object.values(messages.en).includes(message)
}
