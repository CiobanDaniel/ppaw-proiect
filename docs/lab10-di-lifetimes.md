# Laborator 10 - Business Layer și Dependency Injection

## Arhitectură aplicată

Fluxul pentru categorii este acum `route -> CategoryService -> CategoriiAccessor -> SQLAlchemy`.
`CategoryService` conține regula de normalizare și validare a numelui, iar ruta nu mai creează direct accessorul de date.

`backend/service_dependencies.py` este punctul de compoziție FastAPI. Providerul `get_categories_service` primește sesiunea prin `get_db`, construiește repository-ul `CategoriiAccessor` și îl injectează în serviciu. Același serviciu este folosit atât de API-ul REST, cât și de rutele MVC administrative.

## Durata de viață a obiectelor

| Concept .NET | Echivalent FastAPI | Alegere în proiect |
| --- | --- | --- |
| Singleton | obiect global reutilizat | Nu este potrivit pentru `Session` sau servicii care țin date mutable de cerere. |
| Scoped | dependență gestionată pe durata cererii | `get_db` creează o sesiune SQLAlchemy și o închide după răspuns. |
| Transient | instanță nouă la fiecare rezolvare | `CategoryService` și `CategoriiAccessor` sunt construite pentru fiecare cerere. |

Sesiunea SQLAlchemy trebuie să rămână scoped: împărțirea ei între cereri poate păstra tranzacții eșuate sau date din cereri diferite. Serviciul este sigur ca transient deoarece păstrează doar referința la repository-ul cererii curente.

## Cum se schimbă durata de viață

În FastAPI, o dependență obișnuită este creată când este rezolvată. O dependență generator (`yield`), cum este `get_db`, rulează codul de cleanup după cerere. Pentru reutilizare în aceeași cerere, FastAPI memorează implicit rezultatul dependenței; se poate folosi `Depends(get_categories_service, use_cache=False)` dacă este necesară o instanță separată în acea cerere.

Nu se declară `CategoryService` ca global sau singleton cât timp acesta depinde de o sesiune scoped.
