# Autoevaluare și ghid pentru code review — Creator Hub

Data verificării: 14 decembrie 2026. Starea analizată: branch-ul local `codex/ebook-content`. Acest document este un raport de revizie și un suport pentru prezentare, nu documentația finală cerută separat la laborator. Concluziile sunt ale dezvoltatorului și nu reprezintă o evaluare a cadrului didactic.

## 1. Scop și domeniu

Creator Hub este un MVP local pentru o platformă de creatori și cititori. Un vizitator poate explora catalogul și citi conținut gratuit. Un cont poate citi, folosi biblioteca și deveni creator; același cont poate avea și drepturi de administrator. Autorii își pot publica lucrări și pot acumula venituri **simulate**. Administrarea se face prin pagini MVC și prin API-uri protejate.

Revizia de mai jos urmărește structura, separarea responsabilităților, integritatea datelor, validarea, accesul, tratarea erorilor, experiența utilizatorului și testarea. Referința indicată în laborator este [Ten Things You Should Avoid in Your ASP.NET Core Controllers](https://code-maze.com/ten-things-avoid-aspnetcore-controllers/). Proiectul folosește Python/FastAPI, nu ASP.NET; se aplică ideile generale, nu clasele sau mecanismele specifice .NET.

## 2. Hartă de orientare în proiect

| Zonă | Fișiere și responsabilități |
| --- | --- |
| Intrare aplicație | `backend/main.py`: creează aplicația FastAPI, înregistrează routerele, aplică protecția zonei admin și tratează excepții. `backend/config.py` conține căile comune. |
| Model și bază de date | `backend/models.py` și `backend/db/revision_models.py`: modele SQLAlchemy, relații și constrângeri. `alembic/env.py` și `alembic/versions/`: istoricul migrărilor. |
| Acces la date | `backend/crud.py`, `backend/community_accessors.py`, `backend/user_accessors.py`: accesori folosiți în special de administrare. Există și interogări SQLAlchemy direct în unele servicii și rute. |
| Autentificare și acces | `backend/authentication.py` derivă și verifică parolele; `access_sessions.py` gestionează sesiunile; `authorization.py` verifică drepturile; `account_router.py` expune operațiile contului. |
| Administrare MVC | `backend/admin/router.py` agregă `content.py`, `community.py`, `finance.py`, `operations.py`, `docs.py` și `logs.py`. `common.py` oferă dependențe și validări; `log_store.py` păstrează loguri în memorie; `i18n.py` selectează limba. |
| Vederi admin | `backend/templates/base.html`, `error.html` și `backend/templates/admin/<modul>/`: șabloane Jinja2 pentru dashboard, cărți, capitole, utilizatori, categorii, finanțe și celelalte zone. |
| Catalog și citire | `backend/catalog/public.py`, `access.py`, `comments.py`, `library.py`: rute pentru publicații, citire, deblocare, comentarii și bibliotecă. |
| Media | `backend/media/images.py`, `ebooks.py`, `epubs.py`, `videos.py`: încărcare și servire pentru tipurile de fișiere ale capitolelor. |
| Studio creator | `backend/studio/books.py`, `chapters.py`, `revisions.py`, `revision_images.py`, `revision_ebooks.py`, `revision_media.py`: rute pentru schițe și revizii private. |
| Economie simulată | `backend/commerce/points.py` și `subscriptions.py`: API-uri; regulile și tranzacțiile sunt în serviciile corespunzătoare din `backend/services/`. |
| Business Layer | `backend/services/categories.py`, `catalog.py`, `chapter_access.py`, `creator_studio.py`, `studio_chapters.py`, `book_revisions.py`, `author_finance.py`, `revenue.py`, `point_revenue.py`, `point_purchases.py`, `subscriptions.py`. Alte servicii se ocupă de cache, imagini, media și citirea EPUB. |
| Compoziție / DI | `backend/api_dependencies.py`: sesiune DB pe cerere. `backend/service_dependencies.py`: construiește serviciul de categorii și oferă cache-ul. `backend/admin_dependencies.py`: dependențe pentru administrare. |
| Frontend | `frontend/src/App.jsx`: cadrul aplicației; `components/PublicCatalog.jsx`, `PublicationPage.jsx`, `CategoryManager.jsx`; `reader/`, `studio/`, `account/`; `api.js`, `preferences.js`, `languageContext.js` și `errorMessages.js` pentru funcții comune. Stilurile sunt în `App.css`, `index.css` și `workspace.css`. |
| Teste | `tests/`: teste de servicii, autentificare, cache și media; fișierele `test_postgres_*.py` conțin teste de integrare PostgreSQL opționale. |

## 3. Paradigme și straturi: ce pot explica

- **MVC în administrare:** modelele SQLAlchemy descriu datele; șabloanele Jinja2 sunt vederea; rutele din `backend/admin/` primesc cereri, aleg operația și returnează HTML sau redirect. Separarea este pragmatică: unele rute folosesc accesori direct, altele folosesc servicii.
- **API + SPA pentru platforma publică:** React redă interfața, iar FastAPI furnizează JSON și fișiere prin endpointuri. Același server poate servi build-ul frontendului și API-ul.
- **ORM:** SQLAlchemy mapează clasele la tabele și relații; interogările și tranzacțiile folosesc o sesiune. Baza PostgreSQL continuă să aplice chei, constrângeri și alte reguli.
- **Abordare orientată spre baza de date:** schema și relațiile reprezintă centrul proiectului, iar aplicația le folosește prin modele ORM. Trebuie explicat istoricul real: proiectul conține și o migrare inițială Alembic care creează tabele, precum și migrări ulterioare; nu trebuie afirmat că toate modificările au fost generate exclusiv prin reverse engineering. Dacă profesorul folosește o definiție strictă pentru database-first, această alegere trebuie discutată explicit.
- **Servicii:** regulile reutilizabile sunt concentrate în `backend/services/`, dar migrarea nu este completă: câteva rute au încă interogări și compun răspunsuri direct.
- **Dependency injection:** FastAPI rezolvă `Depends(...)`. `get_db` deschide și închide sesiunea pe durata cererii; `get_categories_service` construiește `CategoryService` cu accessorul și cache-ul. FastAPI poate reutiliza rezultatul dependenței în aceeași cerere.

## 4. Fluxuri pe care le pot urmări în cod

### A. Administrarea unei categorii

1. Utilizatorul deschide o pagină din zona admin; `main.py` verifică sesiunea și dreptul de administrator.
2. O rută din `backend/admin/content.py` primește formularul; pentru API, echivalentul se găsește în `backend/api_router.py`.
3. FastAPI injectează `CategoryService` prin `backend/service_dependencies.py`.
4. Serviciul normalizează numele și apelează `CategoriiAccessor` din `backend/crud.py`; constrângerile bazei și tratarea `IntegrityError` protejează unicitatea.
5. Datele sunt returnate prin șablon sau prin schema Pydantic. Modificările reușite invalidează cache-ul local și sunt înregistrate în log.

**De arătat:** `admin/content.py` → `service_dependencies.py` → `services/categories.py` → `crud.py` → modelul `Categorii`.

### B. Vizitatorul deschide un capitol

1. React cere catalogul de la `GET /api/v1/carti` și detaliile de la `GET /api/v1/carti/{id}`.
2. La citire, `GET /api/v1/capitole/{id}/citire` verifică dacă lucrarea și capitolul sunt publicate și dacă accesul este permis. Conținutul șters logic nu trebuie afișat.
3. Pentru accesul permis se creează sau se actualizează o sesiune tehnică de acces; un guest nu primește un cont fictiv în `utilizatori`.
4. Vizualizarea este înregistrată, iar textul și informațiile despre media sunt returnate. Permisiunea pentru fișiere este verificată și la endpointurile media.

**Limită:** vizualizările guest sunt înregistrate; nu există un sistem complet de reclame care să calculeze automat venit din vizualizările guest.

### C. Deblocare și rambursare

1. Un utilizator autentificat confirmă un preț în puncte. `backend/catalog/access.py` apelează logica din `services/chapter_access.py`.
2. Serviciul verifică starea contului și a lucrării, existența accesului, soldul și prețul curent; folosește blocări ale rândurilor pentru operațiile concurente.
3. Deblocarea, debitarea, tranzacția de puncte și venitul simulat se salvează în aceeași tranzacție. O deblocare deja existentă nu ar trebui taxată din nou.
4. `services/point_revenue.py` implementează rambursarea eligibilă în intervalul de 30 de zile, returnarea punctelor și anularea venitului aferent.

**De explicat:** 0,10 RON simulați per punct; 20% comision platformă, 80% autor. Nu există plăți reale.

### D. Schiță, publicare și revizie

1. Utilizatorul autentificat lucrează în `frontend/src/studio/`; rutele `backend/studio/` folosesc identitatea din sesiune.
2. `services/creator_studio.py` verifică proprietatea, profilul creatorului și conținutul înainte de publicare. Schița rămâne privată până la publicare.
3. Pentru o carte publicată, `services/book_revisions.py` gestionează o revizie privată. Versiunea publică rămâne disponibilă până la publicarea reviziei; verificările de versiune împiedică suprascrierea unor modificări concurente.
4. Imaginile, PDF, EPUB și video au module dedicate, inclusiv pentru fișierele aflate în revizie.

### E. Venit și retragere

`services/revenue.py` separă venitul în așteptare, venitul maturizat, suma rezervată și suma plătită. Regulile demonstrative prevăd 30 de zile până la disponibilitate, minimum 50 RON și rezervarea unei cereri pentru șapte zile. `author_finance.py` le leagă de profilul creatorului și verificarea pentru retragere. Nu există integrare bancară reală sau verificare reală a identității.

## 5. Rezultatul reviziei: puncte bune

1. **Module separate pe domenii:** catalog, studio, media, administrare și economie; `main.py` rămâne punctul de compoziție.
2. **Integritate:** chei străine, constrângeri și indexuri în modele/migrări, verificări la nivel de serviciu și tratarea conflictelor de integritate. Ștergerea logică este folosită pentru mai multe entități; categoriile au și ștergere fizică.
3. **Sesiuni și drepturi:** cookie opac pentru sesiune, parolă derivată cu `scrypt`, cont comun cu drepturi suplimentare de administrator și profil separat pentru creator.
4. **Fluxuri financiare simulate:** verificarea soldului și a prețului, identificatori de comandă pentru reluarea cererilor și reguli explicite pentru rambursare și retragere.
5. **Cache și loguri:** cache local cu expirare și invalidare după commit; loguri de aplicație și pagină admin pentru evenimente recente.
6. **Teste:** există teste pentru servicii și fluxuri PostgreSQL, inclusiv acces, bibliotecă, revizii și media.

## 6. Constatări deschise și recomandări

| Prioritate | Constatare și dovezi | Recomandare |
| --- | --- | --- |
| Înainte de publicare pe internet | Cookie-ul de sesiune este configurat cu `secure=False` în `backend/access_sessions.py`; zona MVC folosește formulare și nu am identificat în rutarea admin un mecanism dedicat cu token CSRF. API-urile selectate folosesc `same_origin`, dar asta nu demonstrează protecția completă a tuturor formularelor. | Configurare pentru HTTPS/cookie Secure și evaluare explicită CSRF pentru toate operațiile cu efecte. Mediul actual este local și demonstrativ. |
| Ridicată pentru laborator | Traducerea RO/EN nu este completă: unele titluri de tab, confirmări, stări, mesaje generate de server și loguri rămân în română; preferința a fost introdusă recent în admin. Conținutul introdus de utilizatori nu este tradus automat. | Inventariere și teste pe fiecare ecran în ambele limbi; păstrarea valorilor introduse de utilizatori ca date. |
| Medie | `backend/catalog/public.py` interoghează direct imagini și fișiere, iar `backend/commerce/subscriptions.py` citește direct planurile. `account_router.py` combină rutare, acces la date și unele reguli. | Mutarea treptată a accesului și a regulilor reutilizabile în servicii/accesori; păstrarea rutelor concentrate pe HTTP. Nu este necesară o abstractizare suplimentară pentru fiecare linie. |
| Medie | `backend/crud.py` și `backend/models.py` rămân mari, deși sub limita de 700 de linii verificată anterior. | Separare treptată pe domenii, cu atenție la importurile SQLAlchemy și Alembic și la compatibilitatea pornirii. |
| Medie | Cache-ul și logurile live sunt locale procesului. Modificările directe în DB sau prin alt proces nu invalidează imediat cache-ul; logurile sunt pierdute la restart. | Documentarea limitelor pentru laborator; stocare și invalidare partajată dacă proiectul devine multi-proces sau public. |
| Medie | Planurile de abonament sunt listate printr-un endpoint care cere utilizator autentificat (`backend/commerce/subscriptions.py`). | Clarificare cu profesorul dacă grila cere vizualizare pentru guest; dacă da, expunerea controlată a planurilor publice și păstrarea activării autentificate. |
| Medie | Interfața publică nu a fost verificată vizual în browser în ultima rundă: instrumentul de browser nu a putut fi folosit în acel mediu. | Test manual pe desktop și mobil, cu tastatură, ambele teme și limbi, inclusiv catalog, carte, reader, autentificare și admin. |
| Medie | Nu am identificat un mecanism prin care o operație de business publică un eveniment preluat de doi consumatori independenți. Un handler SQLAlchemy de invalidare și logurile nu demonstrează singure bonusul. | Implementare separată dacă se dorește punctajul bonus și demonstrarea celor doi consumatori. |
| Viitor | Fișierele media sunt stocate în PostgreSQL și au validări de bază; nu există scanare sau transcodare completă. EPUB-ul în browser afișează text simplu. | Potrivit pentru demonstrația locală; înainte de utilizare publică, analiză de stocare, validare și procesare media. |
| Viitor | Reclamele, plățile reale, verificarea identității, datele bancare, reînnoirea automată și anumite acțiuni asupra reviziilor publicate nu sunt implementate complet. | Nu le prezenta ca funcționalități existente; planifică separat cerințele și integrările. |

## 7. Verificări efectuate pentru acest raport

- `python -m unittest discover -s tests` în `.venv`: **77 teste descoperite, 64 trecute, 13 PostgreSQL opționale omise** în această rulare.
- `npm run lint`: trecut.
- `npm run build`: trecut; frontendul de producție a fost generat local în `frontend/dist`.
- `alembic heads`: un singur head, `a7d24c9e135b`.
- Nu am efectuat în această revizie un test end-to-end în browser sau o nouă rulare a testelor PostgreSQL. Un head Alembic nu dovedește că baza locală este actualizată; pentru aceasta se verifică separat `alembic current` și configurația conexiunii.

## 8. Demonstrație sugerată și întrebări posibile

1. Prezintă catalogul ca guest și deschide un capitol gratuit; explică sesiunea de acces fără cont fictiv.
2. Autentifică-te, arată biblioteca și o deblocare cu puncte **simulate**, apoi explică verificarea prețului, tranzacția și eventuala rambursare eligibilă.
3. Arată studioul, o schiță și o revizie privată; nu afirma că toate tipurile de editare sunt implementate fără limitări.
4. Intră în admin și demonstrează CRUD pentru categorii și capitole/cărți, inclusiv relația capitol–carte și ștergerea logică.
5. Deschide API docs protejate, pagina de loguri și un test sau fișier de serviciu.

**De ce servicii?** Pentru a pune regulile de domeniu într-un loc reutilizabil și testabil și a reduce logica din rute. În proiect separarea este aplicată mai bine la categorii decât în toate celelalte module.

**De ce DI?** Ruta declară dependența; FastAPI creează serviciul și sesiunea necesare pentru cerere. Asta simplifică înlocuirea dependențelor la testare și gestiunea sesiunii.

**De ce ștergere logică?** Pentru a ascunde entitatea activă păstrând istoricul asociat. Nu toate entitățile folosesc aceeași politică: de exemplu, categoriile pot fi șterse fizic.

**Ce se întâmplă cu un guest?** Poate explora și citi conținut public gratuit; este reprezentat printr-o sesiune tehnică, nu printr-un utilizator fals. Nu există încă venit automat din reclame pentru această vizualizare.

**Ce e simulat?** Achizițiile, abonamentele, veniturile și retragerile: proiectul nu transferă bani și nu stochează date bancare.

**Ce trebuie îmbunătățit?** Traducerea completă, separarea consecventă a logicii din rute, testarea vizuală și protecțiile/configurarea necesare înainte de o implementare publică.

## 9. Pașii laboratorului

După această autoevaluare: discută și corectează constatările alese, pregătește prezentarea funcționalităților, postează linkul Git în Classroom și solicită verificarea cadrului didactic conform laboratorului. Documentația formală cu secțiunile **Proiectare**, **Implementare** și **Utilizare** va fi elaborată separat.
