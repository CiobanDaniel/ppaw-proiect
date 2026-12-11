# Creator Hub

Creator Hub este un MVP database-first pentru o platformă de tip creator. Aplicația separă catalogul public de administrare, dar folosește aceeași bază de date PostgreSQL, aceeași aplicație FastAPI și aceeași origine HTTP.

## Componente

- Platformă publică React: catalogul cărților publicate și citirea capitolelor gratuite.
- Catalogul permite căutare după titlu, autor sau descriere și filtrare după categorie. Preferințele de temă și limbă pentru catalog sunt salvate în browser; tema este partajată cu administrarea. Traducerea celorlalte ecrane nu este încă completă.
- Sesiuni guest: un vizitator primește un cookie opac; nu se creează un rând fals în `utilizatori`.
- Cont unificat: un utilizator poate deveni creator și poate avea simultan drepturi administrative, fără un al doilea cont.
- Admin MVC: operații de administrare pentru conținut, comunitate, finanțe și sistem.
- API REST: endpointuri Pydantic pentru categorii și catalogul public.
- Documentație OpenAPI: disponibilă numai unui administrator autentificat.
- Înregistrare și autentificare pentru contul comun; creatorii își pot consulta soldul și cererile de retragere din interfața publică.
- Studioul personal permite utilizatorilor autentificați să creeze și să editeze schițe private de cărți și capitole; prima schiță creează profilul de creator nevalidat.
- Editorul de capitole acceptă text simplu sau un subset de Markdown: titluri (`#` până la `###` la începutul liniei), bold (`**text**`), italic (`*text*`), citate (`>`) și elemente de listă (`-`). Previzualizarea și reader-ul afișează HTML-ul introdus ca text.
- Un capitol poate avea până la 30 imagini PNG, JPEG sau WebP, de maximum 5 MiB fiecare. În text formatat, autorul le poate insera pe linii separate folosind butoanele editorului; cele neutilizate în text apar la final, în ordinea stabilită. Înainte de publicare, imaginile pot fi reordonate sau șterse definitiv; pentru o imagine inserată trebuie eliminată și salvată mai întâi referința din text.

## Structură

```text
PPAW/
├── alembic/                    # Migrări PostgreSQL
├── backend/
│   ├── admin/                  # Administrare MVC, pe domenii
│   ├── catalog/                # Catalog public, bibliotecă, comentarii și acces
│   ├── commerce/               # Puncte și abonamente
│   ├── db/                     # Modele ORM suplimentare, grupate pe domenii
│   ├── media/                  # Imagini, PDF, EPUB și video pentru capitole
│   ├── services/               # Logică de aplicație și servicii comune
│   ├── studio/                 # Cărți, capitole și revizii ale creatorilor
│   ├── templates/              # Șabloane pentru administrare
│   ├── api_router.py           # API-ul categoriilor
│   ├── models.py               # Modele ORM și metadate comune
│   ├── crud.py                 # Accesori SQLAlchemy comuni
│   └── main.py                 # Punct de intrare FastAPI
├── frontend/src/
│   ├── account/                # Interfața contului
│   ├── components/             # Catalog și componente de aplicație
│   ├── reader/                 # Afișarea conținutului și comentarii
│   └── studio/                 # Editoarele și studioul creatorului
├── alembic.ini
├── requirements.txt
└── README.md
```

Modulele mutate păstrează aceleași endpointuri și aceeași schemă PostgreSQL; reorganizarea nu necesită o migrare nouă. `backend/main.py` configurează aplicația și înregistrează rutele. Modelele din `backend/db/` sunt încărcate prin `backend/models.py`, inclusiv pentru Alembic.

## Instalare locală

### 1. Mediu Python și dependențe

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Baza de date și migrările

Configurează PostgreSQL prin variabila `DATABASE_URL` sau actualizează configurația locală folosită de aplicație. Apoi rulează migrările:

```powershell
.\.venv\Scripts\alembic.exe upgrade head
```

### 3. Frontendul de producție

FastAPI servește fișierele compilate din `frontend/dist`; Vite nu este necesar la demonstrația finală.

```powershell
Set-Location frontend
npm ci
npm run build
Set-Location ..
```

Pentru dezvoltarea React se poate folosi și `npm run dev`. Configurația Vite trimite automat cererile `/api` către `http://127.0.0.1:8080`.

### 4. Primul administrator

Niciun cont cu parolă implicită nu este introdus în cod sau în migrări. Creează explicit un administrator; parola este solicitată interactiv și stocată derivată cu `scrypt`:

```powershell
.\.venv\Scripts\python.exe -m backend.create_admin admin admin@example.test
```

### 5. Pornirea aplicației

Din rădăcina proiectului:

```powershell
.\.venv\Scripts\uvicorn.exe backend.main:app --reload --port 8080
```

Alternativ, din directorul `backend`:

```powershell
..\.venv\Scripts\uvicorn.exe main:app --reload --port 8080
```

Ambele comenzi sunt suportate.

## Adrese locale

| Adresă | Acces |
| --- | --- |
| [Platformă publică](http://127.0.0.1:8080/) | Public; catalog și capitole gratuite |
| [Cont](http://127.0.0.1:8080/account) și [studio](http://127.0.0.1:8080/studio) | Cont comun; pagini separate pentru creator și cititor |
| [Login admin](http://127.0.0.1:8080/admin/login) | Cont cu rol `admin` |
| [MVC admin](http://127.0.0.1:8080/admin) | Sesiune admin |
| [Loguri live](http://127.0.0.1:8080/admin/loguri) | Sesiune admin; evenimentele recente ale aplicației |
| [Solduri autori](http://127.0.0.1:8080/admin/autori/finante) | Sesiune admin; verifică soldurile și rezervă retrageri pentru autorii activi |
| [CRUD categorii](http://127.0.0.1:8080/admin/categorii-api) | Sesiune admin; consumă `GET`, `POST`, `PUT`, `DELETE` din `/api/categorii` |
| [Swagger/OpenAPI](http://127.0.0.1:8080/admin/docs) | Sesiune admin; folosește același cookie ca MVC-ul |

`/docs`, `/redoc` și `/openapi.json` redirecționează spre zona administrativă. După autentificare, documentația și MVC-ul utilizează același cookie `ppaw_access`.

## API-uri

- `/api/v1/carti` și `/api/v1/carti/{id}` sunt publice și oferă catalogul publicat.
- `/api/v1/capitole/{id}/citire` permite capitolele publicate gratuite sau deblocate și creează/actualizează sesiunea de acces.
- `/api/v1/capitole/{id}/deblocare` permite utilizatorului autentificat să deblocheze un capitol publicat cu punctele existente. Prețul afișat este verificat la confirmare; soldul, deblocarea, tranzacția de puncte și venitul simulat al autorului se salvează atomic. O nouă cerere pentru același capitol nu taxează din nou. Deblocările noi pot fi rambursate în puncte în primele 30 de zile; accesul este retras și venitul asociat este anulat. Deblocările anterioare acestei funcții nu au venit asociat și nu pot fi rambursate automat.
- `/api/cont/biblioteca` permite utilizatorului să adauge, să listeze și să elimine cărți publicate din biblioteca proprie.
- Cititorii autentificați pot comenta la capitolele accesibile și își pot șterge propriile comentarii. Lista afișează cel mult 100 de comentarii active; administratorii le pot modera din MVC.
- `GET /api/categorii` este disponibil pentru citire.
- `POST`, `PUT` și `DELETE /api/categorii` cer o sesiune de administrator.
- `/api/cont/inregistrare`, `/api/cont/login`, `/api/cont/logout` și `/api/cont/me` gestionează contul și sesiunea comună.
- `/api/cont/finante` și operațiile sale folosesc exclusiv utilizatorul din sesiunea curentă; retragerea este disponibilă creatorilor verificați.
- Endpointurile `/api/studio/carti` listează lucrările proprii și permit crearea și editarea schițelor. Fiecare capitol publicat trebuie să conțină text, imagini, PDF, EPUB sau video. Capitolele noi create în studio sunt gratuite; cele existente își păstrează setările de acces.
- Un capitol poate avea câte un PDF și un EPUB de maximum 20 MiB fiecare și un MP4 de maximum 50 MiB. PDF-ul poate fi deschis în browser sau descărcat; EPUB-ul poate fi descărcat sau citit în browser ca text simplu, fără imagini și formatare. Video-ul se poate reda și derula în browser. Publicul primește fișierele doar pentru capitolele gratuite sau deblocate; autorul are acces și la propriile schițe. Toate aceste fișiere pot fi modificate prin revizii private.
- Cărțile publicate pot avea o revizie privată în `revizii_carti`. Autorul poate edita textul și imaginile capitolelor existente și poate adăuga capitole noi. Imaginile noi sunt private până la publicarea reviziei; eliminarea imaginilor publicate devine definitivă la publicare. Dacă versiunea publică sau revizia se schimbă în altă sesiune, publicarea este blocată; resetarea la versiunea publicată înlocuiește revizia după confirmare. Ștergerea capitolelor publicate din revizie nu este încă disponibilă.

După modificări în frontend rulează `npm run build` în directorul `frontend`, apoi repornește aplicația. Verificarea creatorilor este demonstrativă; nu există încă integrare cu o bancă sau cu un serviciu de verificare a identității.

Platforma React are pagini separate pentru cont, studio, bibliotecă, puncte, abonamente și venituri, cu preferințe de limbă și temă păstrate în browser. Titlurile, descrierile și alte date introduse de utilizatori nu sunt traduse automat. Panoul MVC administrativ folosește încă propriile template-uri în limba română; traducerea sa completă nu este încă implementată. Pentru erorile API fără o traducere dedicată, interfața engleză afișează un mesaj general.

## Economie simulată

Nu se procesează bani reali. Pachetele demonstrative sunt 100 puncte pentru 10 RON și 500 pentru 50 RON. O deblocare este evaluată la 0,10 RON simulați per punct: 80% reprezintă venitul simulat al autorului și 20% comisionul platformei. Această regulă se aplică inclusiv punctelor introduse manual sau promoțional, finanțate implicit de platforma demonstrativă. Venitul rămâne indisponibil 30 de zile; rambursarea unei deblocări în această perioadă returnează punctele și anulează venitul. Valorile nu reprezintă bani reali.

Abonamentele configurate de administrator se activează simulat pe 30 de zile, fără reînnoire automată, și acordă 10 puncte pentru fiecare RON simulat, rotunjit în jos la punct întreg. Aceste puncte se folosesc pentru deblocări; abonamentul nu acordă acces nelimitat la toate capitolele. Se permite un singur abonament activ. Rambursarea administrativă a unei plăți pentru puncte sau abonament este respinsă dacă soldul nu mai acoperă punctele acordate. Comenzile folosesc identificatori pentru a evita dublarea la reîncercarea aceleiași cereri; interfața păstrează identificatorul cât timp pagina rămâne deschisă.

## Laboratorul 11: cache și loguri

Serviciul `MemoryCache` este injectat în serviciul de categorii și în catalogul public. Sunt memorate lista și detaliile categoriilor și lista publică de cărți, ca date independente de sesiunile SQLAlchemy. Intrările expiră după 60 de secunde, iar cache-ul are maximum 512 intrări; aceste valori pot fi schimbate la construirea serviciului. Detaliile cărților, capitolele, verificările de acces și datele financiare sunt citite în continuare din baza de date.

Orice commit reușit prin `SessionLocal` invalidează întregul cache local, inclusiv după adăugări, actualizări și ștergeri în MVC sau studio. Este o invalidare conservatoare: și modificările fără legătură cu catalogul golesc cache-ul. O citire începută înaintea invalidării nu poate repopula cache-ul cu vechea valoare. Cache-ul aparține unui singur proces; modificările făcute direct în DBeaver, prin altă aplicație sau în alt worker nu îl invalidează și pot rămâne invizibile până la expirarea intrărilor. Pentru mai multe procese ar fi necesar un mecanism de invalidare comun.

Operațiile reușite de creare, actualizare și ștergere a categoriilor sunt înregistrate prin `logging`, cu identificatorul categoriei, în logul serverului Uvicorn, afișat în terminal. Conflictele de integritate interceptate de serviciu sunt înregistrate ca avertismente. Nu sunt incluse numele și descrierile categoriilor, parole sau conținut privat. Logurile nu sunt persistate automat într-un fișier.

Pagina administrativă `Sistem → Loguri live` afișează evenimentele aplicative înregistrate explicit: operațiile pe categorii și publicarea cărților sau reviziilor. Se actualizează la două secunde și permite filtrarea, căutarea și pauza. Păstrează în memorie maximum 300 de evenimente ale procesului curent; acestea se pierd la repornire și nu includ automat toate mesajele Uvicorn, cererile HTTP sau evenimentele altor procese. Nu constituie un jurnal persistent de audit.

Rulează testele cu `.\.venv\Scripts\python.exe -m unittest discover -s tests`. Testul de integrare al cache-ului folosește o bază SQLite temporară în memorie și verifică invalidarea după creare, editare și ștergere.

## Git și fișiere locale

`.gitignore` exclude artefactele locale: medii virtuale, `__pycache__`, fișiere `.pyc`, directoare `tmp/`, buildul React, `.env`, loguri și cache-uri de test. Nu adăuga manual `frontend/dist`, fișiere temporare sau cache-uri Python în commituri.

## Reguli de integritate

- Ștergerea din interfață este logică pentru utilizatori, cărți, capitole, recenzii și comentarii; sesiunile unui utilizator șters sunt revocate.
- Baza de date validează stările principale, intervalele de date, soldul de puncte, unicitatea numelor de categorii și a cheilor de configurare.
- Rambursările anulează abonamentul, punctele și veniturile autorului asociate. Cererile de retragere aprobate nu pot depăși venitul neanulat disponibil.
- Fiecare venit devine disponibil după 30 de zile. O cerere de retragere necesită minimum 50 RON, rezervă soldul pentru șapte zile și expiră automat dacă nu este procesată.
- Istoricul plăților, retragerilor, veniturilor, abonamentelor, rapoartelor și tranzacțiilor de puncte este protejat de ștergerile fizice în cascadă.
- `utilizator_roluri` acordă drepturi suplimentare, iar `profiluri_autori` separă publicarea de verificarea pentru retrageri. Datele bancare nu sunt încă stocate; ele vor necesita un modul dedicat de criptare înainte de a fi introduse.

### Migrarea către contul unificat

Migrarea `a91e2b7c4d8f` păstrează conturile existente și transformă automat datele vechi: utilizatorii cu rolul vechi `admin` primesc grantul `admin`, iar cei cu rolul vechi `autor` primesc un profil de creator activ, însă neverificat pentru retrageri. Coloana veche `utilizatori.rol` este păstrată temporar numai pentru compatibilitate; noile verificări de acces folosesc granturile și profilul de creator.

Un creator poate avea draft-uri în starea `nevalidat`; prima publicare îl activează. Retragerile cer atât creator activ, cât și verificare aprobată. Auditul verificării stochează doar decizia și observațiile; nu introduce date bancare necriptate.

După actualizarea codului, rulează întotdeauna migrările înainte de pornirea aplicației:

```powershell
.\.venv\Scripts\alembic.exe upgrade head
```

Migrarea `f8b4e1d3c729` adaugă formatul conținutului capitolelor. Capitolele existente rămân text simplu; formatul poate fi schimbat explicit la editare. Acesta este un subset de Markdown, fără linkuri, imagini sau HTML încorporat.

Migrarea `c7f3b2a19d54` adaugă imaginile ordonate în `imagini_capitol`; fișierele sunt incluse în backupul bazei de date. Doar autorul poate vedea imaginile schițelor sale. Cititorii pot accesa imaginile capitolelor publicate gratuite sau deblocate. Tipul imaginii este verificat după semnătură; această versiune demonstrativă nu reprocesează imaginile sau scanează conținutul încărcat.

Migrarea `d5c8a9e31f72` adaugă reviziile private pentru cărțile publicate; versiunea publică rămâne disponibilă până la publicarea reviziei.

Migrarea `f48c2a8b7e91` adaugă stocarea privată pentru imaginile noi din revizii. Salvează revizia înainte de încărcare; la publicare fișierele și referințele lor sunt transferate atomic în capitole. Resetarea reviziei elimină fișierele private ale acesteia.

Migrarea `e71c0a42d9f3` adaugă tabelul `ebookuri_capitole`, care păstrează PDF-ul în PostgreSQL și, prin urmare, în backupul bazei de date. Încărcarea verifică dimensiunea și marcajele de început și sfârșit ale PDF-ului, dar nu validează complet structura și nu scanează fișierul pentru conținut malițios; este o implementare demonstrativă.

Migrarea `a6b2e9c14d03` adaugă `ebookuri_revizii` pentru PDF-urile private ale reviziilor. Cititorii continuă să primească fișierul publicat până la publicarea reviziei; atunci înlocuirea sau eliminarea este aplicată în aceeași tranzacție ca restul modificărilor. Resetarea reviziei elimină fișierele private ale acesteia.

Migrarea `d4a91f0b7e26` stochează temporar EPUB și video în revizii; publicarea sau resetarea aplică, respectiv elimină, fișierele private. Migrările `e5b02a7c913f`, `f6c13b8d024a` și `a7d24c9e135b` adaugă identificatorii comenzilor simulate, legătura dintre deblocări și veniturile autorilor, precum și evidența rambursărilor.

Migrările `b2f7c18e460d` și `c3f8d29a501e` adaugă `video_capitole` și `epub_capitole`; fișierele intră în backupul PostgreSQL. Pentru video se verifică doar semnătura containerului MP4, nu și codecurile; pentru EPUB se verifică elemente de bază ale arhivei, nu validitatea completă a cărții. Fișierele nu sunt scanate sau transcodate. Limitele și stocarea în baza de date sunt destinate demonstrației locale, nu unui serviciu video de producție.

Testul opțional PostgreSQL rulează fluxul de schiță și publicare într-o tranzacție anulată la final: setează `$env:PPAW_TEST_POSTGRES='1'`, apoi rulează `.\.venv\Scripts\python.exe -m unittest tests.test_postgres_workflow -v`.

Pentru istoricul proiectului, păstrează commiturile mici și tematice, cu cel mult cinci fișiere per commit. Push-ul și PR-ul se fac după verificarea locală a tuturor commiturilor.
