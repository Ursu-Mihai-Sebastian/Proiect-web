# Modelul de Date, Persistenta si Rutele

[Inapoi la README](../README.md)

Acest document descrie modelul de date implementat in prototipul din Etapa 3 (`app/models.py`), regulile care il protejeaza, mecanismul de persistenta (SQLite + SQLAlchemy) si rutele care citesc sau scriu in baza de date.

---

## 1. Schema bazei de date

```mermaid
erDiagram
    USERS ||--o{ SESSIONS : "propune (speaker_id)"
    CATEGORIES ||--o{ SESSIONS : "clasifica"
    ROOMS |o--o{ SESSIONS : "gazduieste"
    USERS ||--o{ REGISTRATIONS : "rezerva"
    SESSIONS ||--o{ REGISTRATIONS : "are inscrieri"
    SESSIONS ||--o{ FEEDBACK : "primeste (anonim)"
    USERS ||--o{ CERTIFICATES : "obtine"
    SESSIONS ||--o{ CERTIFICATES : "genereaza"

    USERS {
        int id PK
        string full_name
        string email UK
        string password_hash
        string role
        datetime created_at
    }

    ROOMS {
        int id PK
        string name UK
        string location
        int capacity
    }

    CATEGORIES {
        int id PK
        string name UK
    }

    SESSIONS {
        int id PK
        int speaker_id FK
        int category_id FK
        int room_id FK
        string title
        text description
        string level
        int duration_minutes
        text prerequisites
        string preferred_schedule
        string status
        text rejection_reason
        datetime start_time
        datetime end_time
        int max_capacity
        datetime created_at
    }

    REGISTRATIONS {
        int id PK
        int user_id FK
        int session_id FK
        string status
        boolean feedback_submitted
        datetime registered_at
    }

    FEEDBACK {
        int id PK
        int session_id FK
        int content_rating
        int clarity_rating
        int practicality_rating
        text comment
        datetime submitted_at
    }

    CERTIFICATES {
        int id PK
        int user_id FK
        int session_id FK
        string certificate_code UK
        datetime issued_at
    }
```

Toate cele 7 tabele sunt prezente in cod. Tabelele `users`, `rooms`, `categories`, `sessions` si `registrations` sunt folosite activ de aplicatie. Tabelele `feedback` si `certificates` (si valoarea `ATTENDED` a statusului unei inscrieri) exista in schema, dar o sa fie populate in etapa 4, odata cu importul prezentei din CSV, feedback-ul anonim si certificatele.

### Conventii valabile pentru toate tabelele

- **Cheile primare** sunt `INTEGER` simplu; in SQLite acestea devin automat alias pentru `rowid` si se auto-incrementeaza (SQLAlchemy nu adauga cuvantul `AUTOINCREMENT`).
- **Valorile implicite** (`status`, `role`, `created_at`, `registered_at`, `feedback_submitted` etc.) sunt setate **de aplicatie** (`default=` in modelele SQLAlchemy), nu prin `DEFAULT` in baza de date. Un `INSERT` facut direct in SQL trebuie deci sa le furnizeze explicit.
- **Datele calendaristice** (`DATETIME`) sunt salvate ca text ISO, fara fus orar, in ora serverului (`datetime.now`).
- **Valorile enumerate** (roluri, niveluri, statusuri) sunt `VARCHAR` protejate de constrangeri `CHECK` (SQLite nu are `ENUM`). Valorile permise sunt definite o singura data in `models.py` (`ROLES`, `LEVELS`, `SESSION_STATUSES`, `REGISTRATION_STATUSES`).

### Tabela `users`
Conturile utilizatorilor (participanti, speakeri, administratori).

| Coloana | Tip | Constrangeri | Descriere |
|---|---|---|---|
| `id` | INTEGER | PK | |
| `full_name` | VARCHAR(100) | NOT NULL | Numele afisat in agenda si pe certificat. |
| `email` | VARCHAR(255) | NOT NULL, UNIQUE | Salvat intotdeauna cu litere mici (`strip().lower()` la inregistrare si login), deci unicitatea nu tine cont de majuscule. |
| `password_hash` | TEXT | NOT NULL | Doar hash criptografic (`werkzeug.security`); parola in clar nu se salveaza niciodata. |
| `role` | VARCHAR(20) | NOT NULL, `CHECK role IN ('PARTICIPANT','SPEAKER','ADMIN')` | Implicit `PARTICIPANT`. Conturile noi sunt mereu `PARTICIPANT`; rolul se schimba doar de un admin. |
| `created_at` | DATETIME | NOT NULL | |

### Tabela `rooms`
Salile si laboratoarele disponibile.

| Coloana | Tip | Constrangeri | Descriere |
|---|---|---|---|
| `id` | INTEGER | PK | |
| `name` | VARCHAR(100) | NOT NULL, UNIQUE | Ex: „Lab 3”, „Aula A1”. |
| `location` | VARCHAR(150) | NOT NULL | Cladirea / etajul. |
| `capacity` | INTEGER | NOT NULL, `CHECK capacity > 0` | Capacitatea maxima. Formularul admin accepta 1–500. |

### Tabela `categories`
Categoriile tehnice ale atelierelor (Web, AI, Securitate, DevOps).

| Coloana | Tip | Constrangeri |
|---|---|---|
| `id` | INTEGER | PK |
| `name` | VARCHAR(80) | NOT NULL, UNIQUE |

### Tabela `sessions`
Propunerile de ateliere si sesiunile programate. Aceeasi tabela pastreaza intregul ciclu de viata: o propunere (`PENDING`) devine sesiune programata (`SCHEDULED`) sau este respinsa (`REJECTED`), fara a copia date intre tabele.

| Coloana | Tip | Constrangeri | Descriere |
|---|---|---|---|
| `id` | INTEGER | PK | |
| `speaker_id` | INTEGER | NOT NULL, FK → `users.id` **ON DELETE RESTRICT** | Un speaker care are sesiuni nu poate fi sters. |
| `category_id` | INTEGER | NOT NULL, FK → `categories.id` | |
| `room_id` | INTEGER | NULL, FK → `rooms.id` | Gol cat timp propunerea e `PENDING`; completat la aprobare. |
| `title` | VARCHAR(200) | NOT NULL | |
| `description` | TEXT | NOT NULL | |
| `level` | VARCHAR(20) | NOT NULL, `CHECK level IN ('BEGINNER','INTERMEDIATE','ADVANCED')` | |
| `duration_minutes` | INTEGER | NOT NULL, `CHECK duration_minutes > 0` | Formularul accepta 15–480 de minute. |
| `prerequisites` | TEXT | NULL | Cerinte tehnice pentru participanti. |
| `preferred_schedule` | VARCHAR(150) | NULL | Preferinta orara a speakerului, orientativa pentru admin. |
| `status` | VARCHAR(20) | NOT NULL, `CHECK status IN ('PENDING','SCHEDULED','REJECTED')` | Implicit `PENDING`. |
| `rejection_reason` | TEXT | NULL | Obligatoriu (minimum 5 caractere) la respingere; sters la aprobare. |
| `start_time` | DATETIME | NULL | Stabilit la aprobare. |
| `end_time` | DATETIME | NULL, `CHECK end_time IS NULL OR end_time > start_time` | Calculat la aprobare: `start_time + duration_minutes`. |
| `max_capacity` | INTEGER | NULL, `CHECK max_capacity IS NULL OR max_capacity > 0` | **Copie** a `rooms.capacity` din momentul aprobarii. |
| `created_at` | DATETIME | NOT NULL | |

Decizii de proiectare:

- `max_capacity` este copiat intentionat din sala: daca ulterior se modifica capacitatea salii, sesiunile deja programate si rezervarile lor nu sunt afectate.
- **Numarul de locuri libere nu este stocat.** Este calculat de fiecare data: `max_capacity − numarul de inscrieri cu status REGISTERED sau ATTENDED` (`Session.seats_left()`). Astfel nu exista un contor care sa se desincronizeze de inscrieri, cu pretul unei interogari `COUNT` la fiecare afisare si cu necesitatea de a proteja rezervarea printr-o tranzactie (vezi sectiunea 4.3).

### Tabela `registrations`
Rezervarile si evidenta prezentei. Este tabela de legatura N : M dintre `users` si `sessions`.

| Coloana | Tip | Constrangeri | Descriere |
|---|---|---|---|
| `id` | INTEGER | PK | |
| `user_id` | INTEGER | NOT NULL, FK → `users.id` ON DELETE CASCADE | |
| `session_id` | INTEGER | NOT NULL, FK → `sessions.id` ON DELETE CASCADE | |
| `status` | VARCHAR(20) | NOT NULL, `CHECK status IN ('REGISTERED','CANCELLED','ATTENDED')` | Implicit `REGISTERED`. |
| `feedback_submitted` | BOOLEAN | NOT NULL | Implicit `false`. Va bloca trimiterea multipla de feedback (Etapa 4). |
| `registered_at` | DATETIME | NOT NULL | Actualizat cand o inscriere anulata este reactivata. |
| – | – | `UNIQUE(user_id, session_id)` | Un participant are cel mult un rand pe sesiune. |

### Tabela `feedback` *(populata in Etapa 4)*
Evaluari anonime. **Nu contine `user_id`**, deci o recenzie nu poate fi legata de un participant prin structura bazei.

| Coloana | Tip | Constrangeri |
|---|---|---|
| `id` | INTEGER | PK |
| `session_id` | INTEGER | NOT NULL, FK → `sessions.id` ON DELETE CASCADE |
| `content_rating` | INTEGER | NOT NULL, `CHECK BETWEEN 1 AND 5` |
| `clarity_rating` | INTEGER | NOT NULL, `CHECK BETWEEN 1 AND 5` |
| `practicality_rating` | INTEGER | NOT NULL, `CHECK BETWEEN 1 AND 5` |
| `comment` | TEXT | NULL |
| `submitted_at` | DATETIME | NOT NULL |

### Tabela `certificates` *(populata in Etapa 4)*
Diplomele digitale emise dupa confirmarea prezentei si trimiterea feedback-ului.

| Coloana | Tip | Constrangeri |
|---|---|---|
| `id` | INTEGER | PK |
| `user_id` | INTEGER | NOT NULL, FK → `users.id` ON DELETE CASCADE |
| `session_id` | INTEGER | NOT NULL, FK → `sessions.id` ON DELETE CASCADE |
| `certificate_code` | VARCHAR(36) | NOT NULL, UNIQUE (UUID v4) |
| `issued_at` | DATETIME | NOT NULL |
| – | – | `UNIQUE(user_id, session_id)` |

---

## 2. Relatii si cicluri de viata

### Relatii

- `users` 1 : N `sessions` — un speaker poate propune mai multe ateliere; fiecare atelier are un singur speaker.
- `rooms` 1 : N `sessions` (optional, `room_id` poate fi `NULL`) si `categories` 1 : N `sessions`.
- `users` N : M `sessions` prin `registrations`.
- `sessions` 1 : N `feedback` si `users` / `sessions` N : M prin `certificates`.

### Ciclul de viata al unei sesiuni (`sessions.status`)

```mermaid
stateDiagram-v2
    [*] --> PENDING : speakerul trimite propunerea
    PENDING --> SCHEDULED : admin aproba (sala + ora, fara coliziuni)
    PENDING --> REJECTED : admin respinge (motiv obligatoriu)
```

Doar o propunere `PENDING` poate fi aprobata sau respinsa; `SCHEDULED` si `REJECTED` sunt stari finale in Etapa 3 (altfel serviciul raspunde `409`). Doar sesiunile `SCHEDULED` apar in agenda si pot fi rezervate; pentru oricare alta, API-ul raspunde `404`.

### Ciclul de viata al unei inscrieri (`registrations.status`)

```mermaid
stateDiagram-v2
    [*] --> REGISTERED : rezervare
    REGISTERED --> CANCELLED : anulare (inainte de start)
    CANCELLED --> REGISTERED : rezervare din nou (acelasi rand)
    REGISTERED --> ATTENDED : import prezenta CSV (Etapa 4)
```

`REGISTERED` si `ATTENDED` sunt stari **active** (ocupa un loc si blocheaza suprapunerile din program); `CANCELLED` elibereaza locul. Anularea functioneaza doar din `REGISTERED`.

### Reguli de integritate si unde sunt impuse

| Regula | In baza de date | In aplicatie |
|---|---|---|
| Email unic | `UNIQUE(email)` | verificare la inregistrare → `409` |
| Fara inscrieri duble | `UNIQUE(user_id, session_id)` | verificare in `book_seat` → `409`; `IntegrityError` prins ca plasa de siguranta |
| Fara certificate duble | `UNIQUE(user_id, session_id)` | – (Etapa 4) |
| Roluri, niveluri, statusuri valide | `CHECK ... IN (...)` | `RoleForm`, `ProposalForm`, filtrul `/api/sessions` |
| Capacitate, durata, nota 1–5 pozitive | `CHECK` | validatori WTForms (`NumberRange`) |
| `end_time > start_time` | `CHECK` | `end_time` calculat din durata |
| Speaker cu sesiuni nu se sterge | `ON DELETE RESTRICT` | – |
| Sala / categorie folosita nu se sterge | FK (stergerea ar esua cu `PRAGMA foreign_keys=ON`) | verificare explicita + mesaj de eroare in panoul admin |
| Locuri disponibile | – (valoare calculata) | `seats_left()` in `book_seat`, sub tranzactie `BEGIN IMMEDIATE` |
| Suprapunere in programul participantului | – | interogare de intervale in `book_seat` → `400` |
| Coliziune de sala / speaker la programare | – | `approve_proposal` → `409` |
| Feedback anonim | fara coloana `user_id` in `feedback` | – |

Constrangerile din baza de date sunt a doua linie de aparare: chiar daca o eroare de cod ar trece de validarea din Python, baza refuza datele invalide.

### Regula de suprapunere

Doua intervale se suprapun daca `start_a < end_b` **si** `start_b < end_a`. Sesiuni care se succed exact (una se termina la 11:30, alta incepe la 11:30) nu se considera suprapuse. Aceeasi regula se aplica la rezervare (programul participantului) si la aprobare (sala si speaker, doar fata de sesiunile `SCHEDULED`).

---

## 3. Specificatia rutelor

Aplicatia combina rute randate pe server (Jinja2) cu endpoint-uri JSON (`/api/*`) apelate prin `Fetch API`. Rutele `/api/*` raspund mereu in JSON, inclusiv la erori: `{"ok": false, "error": "mesaj"}`. Coloana **Date** arata tabelele atinse de ruta.

| Metoda | Ruta | Acces | Descriere | Succes | Erori uzuale | Date | Stadiu |
|---|---|---|---|---|---|---|---|
| `GET`/`POST` | `/register` | Public | Creeaza cont (`role = PARTICIPANT`). | `302` → `/login` | `400`, `409` (email existent) | `users` (W) | Etapa 3 |
| `GET`/`POST` | `/login` | Public | Autentifica utilizatorul. | `302` → `/agenda` sau `next` intern | `400`, `401` | `users` (R) | Etapa 3 |
| `POST` | `/logout` | Autentificat | Inchide sesiunea. | `302` → `/agenda` | `302` → `/login` (neautentificat) | – | Etapa 3 |
| `GET` | `/` | Public | Redirect la agenda. | `302` | – | – | Etapa 3 |
| `GET` | `/agenda` | Public | Sesiunile `SCHEDULED`, cronologic. | `200` | – | `sessions`, `categories`, `registrations` (R) | Etapa 3 |
| `GET` | `/agenda/<id>` | Public | Detaliile unei sesiuni programate. | `200` | `404` | `sessions` (R) | Etapa 3 |
| `GET` | `/api/sessions` | Public | Sesiuni filtrate (`?category=<id>&level=<nivel>`). | `200` JSON | `400` (filtru invalid) | `sessions` (R) | Etapa 3 |
| `POST` | `/api/sessions/<id>/book` | Participant | Rezerva un loc. | `201` JSON | `400` (suprapunere / sesiune inceputa), `401`, `403`, `404`, `409` (epuizat / deja rezervat) | `registrations` (W) | Etapa 3 |
| `POST` | `/api/sessions/<id>/cancel` | Participant | Anuleaza rezervarea activa. | `200` JSON | `400` (sesiune inceputa), `401`, `403`, `404` | `registrations` (W) | Etapa 3 |
| `GET` | `/my-schedule` | Participant | Atelierele rezervate. | `200` | `302` → `/login`, `403` | `registrations`, `sessions` (R) | Etapa 3 |
| `GET` | `/proposals` | Speaker | Propunerile proprii si statusul lor. | `200` | `403` | `sessions` (R) | Etapa 3 |
| `GET`/`POST` | `/proposals/new` | Speaker | Trimite o propunere (`PENDING`). | `302` → `/proposals` | `400`, `403` | `sessions` (W) | Etapa 3 |
| `GET` | `/admin/` | Admin | Panou cu statistici. | `200` | `403` | toate (R, `COUNT`) | Etapa 3 |
| `GET` | `/admin/proposals?status=` | Admin | Propuneri dupa status (implicit `PENDING`). | `200` | `403` | `sessions` (R) | Etapa 3 |
| `GET` | `/admin/proposals/<id>` | Admin | Pagina de evaluare. | `200` | `403`, `404` | `sessions`, `rooms` (R) | Etapa 3 |
| `POST` | `/admin/proposals/<id>/approve` | Admin | Aproba: sala, ora, capacitate. | `302` | `400` (date invalide / ora in trecut), `403`, `404`, `409` (coliziune sala/speaker sau nu e `PENDING`) | `sessions` (W) | Etapa 3 |
| `POST` | `/admin/proposals/<id>/reject` | Admin | Respinge cu motiv obligatoriu. | `302` | `400` (motiv lipsa), `403`, `404`, `409` (nu e `PENDING`) | `sessions` (W) | Etapa 3 |
| `GET`/`POST` | `/admin/rooms` | Admin | Lista salilor / adaugare sala. | `302` dupa adaugare | `400`, `403`, `409` (nume existent) | `rooms` (R/W) | Etapa 3 |
| `POST` | `/admin/rooms/<id>/delete` | Admin | Sterge o sala nefolosita. | `302` | `403`, `404`; sala folosita → mesaj de eroare | `rooms` (W) | Etapa 3 |
| `GET`/`POST` | `/admin/categories` | Admin | Lista categoriilor / adaugare. | `302` dupa adaugare | `400`, `403`, `409` (nume existent) | `categories` (R/W) | Etapa 3 |
| `POST` | `/admin/categories/<id>/delete` | Admin | Sterge o categorie nefolosita. | `302` | `403`, `404`; categorie folosita → mesaj de eroare | `categories` (W) | Etapa 3 |
| `GET` | `/admin/users` | Admin | Lista utilizatorilor. | `200` | `403` | `users` (R) | Etapa 3 |
| `POST` | `/admin/users/<id>/role` | Admin | Schimba rolul unui utilizator. | `302` | `403`, `404`; rol invalid sau eliminarea propriului rol de admin → mesaj de eroare | `users` (W) | Etapa 3 |
| `POST` | `/sessions/<id>/feedback` | Participant | Feedback anonim (doar pentru `ATTENDED`). | `302` | `400`, `403`, `409` | `feedback`, `registrations` | Etapa 4 |
| `GET` | `/certificates/<code>` | Participant | Diploma cu serie UUID. | `200` | `403`, `404` | `certificates` | Etapa 4 |
| `POST` | `/admin/sessions/<id>/attendance` | Admin | Import atomic prezenta din `.csv`. | `302` | `400`, `403` | `registrations` | Etapa 4 |
| `GET` | `/admin/reports/export` | Admin | Raport eveniment in `.csv`. | `200` (`text/csv`) | `403` | mai multe | Etapa 4 |

Toate cererile `POST` din formulare sunt protejate cu token CSRF (Flask-WTF); in testele automate protectia este dezactivata doar prin `TestConfig`.

---

## 4. Mecanismul de persistenta

### 4.1. Stocare

- Datele sunt salvate intr-o baza **SQLite**, un singur fisier: `instance/techpulse.db`. Folderul `instance/` este creat automat de `create_app()` si este exclus din Git (`.gitignore` exclude `instance/` si `*.db`), deci fiecare membru al echipei are propria baza locala; baza nu se urca pe GitHub.
- Adresa bazei vine din variabila `DATABASE_URL`; implicit este `sqlite:///techpulse.db`, rezolvata de Flask-SQLAlchemy in folderul `instance/`. In teste se foloseste un fisier SQLite temporar, nou la fiecare test.
- Accesul se face prin **Flask-SQLAlchemy / SQLAlchemy 2 ORM** (`app/models.py`); interogarile sunt parametrizate automat, deci textul introdus de utilizator nu poate modifica comanda SQL (protectie la SQL Injection).

### 4.2. Crearea schemei

- La pornire, `create_app()` apeleaza `db.create_all()`, care creeaza **doar tabelele lipsa**, impreuna cu constrangerile `UNIQUE`, `CHECK` si cheile externe.
- Proiectul **nu foloseste inca migrari** (Alembic). `create_all()` nu modifica un tabel deja existent: daca se schimba un model dupa ce baza a fost creata, noua structura nu apare. Solutia in dezvoltare este `flask --app app:create_app seed --reset`, care sterge si recreeaza toate tabelele (si datele de proba). Pentru o baza cu date reale ar fi necesare migrari.

### 4.3. Datele de proba (`seed`)

Comanda `flask --app app:create_app seed` populeaza baza daca este goala (altfel afiseaza un mesaj si nu face nimic; `--reset` o reface de la zero):

| Tip | Date |
|---|---|
| Conturi (parola `Demo1234!`) | `admin@techpulse.example` (ADMIN), `speaker@techpulse.example` – Radu Ionescu, `speaker2@techpulse.example` – Elena Dobre (SPEAKER), `student@techpulse.example` – Ana Popescu, `student2@techpulse.example` – Mihai Stan (PARTICIPANT) |
| Sali | Lab 3 (25 locuri), Lab 2 (2 locuri), Aula A1 (80 locuri) |
| Categorii | Web, AI, Securitate, DevOps |
| Sesiuni `SCHEDULED` (la 7 zile de la rulare) | „REST API cu Flask” 10:00–11:30, Lab 3; „Introducere in MLOps” 10:00–11:00, Aula A1; „Front-end accesibil cu HTML5” 13:00–14:30, Lab 2 |
| Propunere `PENDING` | „Securitate in API-uri”, 60 min, Radu Ionescu |
| Inscriere | Mihai Stan la „Front-end accesibil cu HTML5” (in Lab 2 ramane un singur loc) |

Datele sunt alese ca sa produca situatiile de testat: sesiuni la aceeasi ora (suprapunere), o sala cu un singur loc liber (ultimul loc), un speaker deja ocupat la 10:00 (coliziune de speaker). Data sesiunilor se calculeaza relativ la ziua rularii, deci seed-ul produce mereu sesiuni viitoare.

### 4.4. Integritate si concurenta

- **Chei externe active.** SQLite nu verifica cheile externe implicit; la fiecare conexiune se executa `PRAGMA foreign_keys=ON` (`app/extensions.py`).
- **Tranzactii cu `BEGIN IMMEDIATE`.** Driverul `sqlite3` din Python porneste tranzactiile in mod propriu si tarziu, ceea ce lasa o fereastra intre „citesc numarul de locuri” si „scriu rezervarea”. Pentru a o inchide, `extensions.py` dezactiveaza comportamentul implicit al driverului (`isolation_level = None`) si porneste fiecare tranzactie SQLAlchemy cu `BEGIN IMMEDIATE`, care obtine imediat blocarea de scriere. Astfel, verificarea capacitatii si inserarea rezervarii se fac atomic: daca doi participanti cer ultimul loc simultan, al doilea asteapta, vede sala plina si primeste `409`. Acelasi mecanism protejeaza si verificarea coliziunilor la aprobarea unei propuneri.
- **Verificat prin test.** `test_last_seat_race` ruleaza doua fire de executie care cer ultimul loc; rezultatul asteptat este un `201` si un `409`. Testul pica daca tranzactia porneste cu `BEGIN` simplu, deci detecteaza chiar problema pentru care exista mecanismul.
- **Inscrieri anulate.** Randul nu se sterge, ci trece in `CANCELLED`; la o noua rezervare acelasi rand revine in `REGISTERED`. Se respecta `UNIQUE(user_id, session_id)` si se pastreaza istoricul.
- **Erori de integritate.** Daca baza respinge o scriere (`IntegrityError`), aplicatia face `rollback` si raspunde cu un mesaj controlat, nu cu eroare `500`.
- **Stergeri protejate.** Sala sau categoria folosita de sesiuni nu poate fi stearsa din panoul admin; speakerul cu sesiuni este protejat prin `ON DELETE RESTRICT`. La stergerea unui utilizator sau a unei sesiuni, inscrierile, feedback-ul si certificatele asociate se sterg in cascada (`ON DELETE CASCADE`).

### 4.5. Persistenta sesiunii de autentificare

Sesiunea utilizatorului nu este salvata in baza de date: Flask-Login pastreaza ID-ul utilizatorului intr-un cookie semnat cu `SECRET_KEY`, marcat `HttpOnly` si `SameSite=Lax`. La fiecare cerere, `user_loader` reincarca utilizatorul din tabela `users`, deci schimbarea rolului de catre un admin se aplica la urmatoarea cerere, fara reconectare.

`SECRET_KEY` se citeste din `.env`. Daca lipseste, se genereaza una aleatoare la fiecare pornire, iar cookie-urile existente devin invalide dupa repornire (utilizatorii trebuie sa se autentifice din nou).

### 4.6. Limitari cunoscute ale persistentei

- **Scrieri serializate.** `BEGIN IMMEDIATE` ia blocarea de scriere la inceputul fiecarei tranzactii, deci cererile care ating baza se executa practic una dupa alta. Pentru o conferinta studenteasca este suficient; la trafic mare ar fi necesara o baza precum PostgreSQL. Modulul `sqlite3` asteapta implicit cateva secunde blocarea; sub sarcina foarte mare o cerere ar putea esua cu „database is locked”.
- **Fara fus orar.** Orele sunt salvate in ora serverului, fara fus orar.
- **Fara migrari** (vezi 4.2).
- **Fara indecsi suplimentari.** Exista doar indecsii creati automat de `PRIMARY KEY` si `UNIQUE`; interogarile dupa `sessions.status` sau `sessions.start_time` fac parcurgere completa, acceptabil pentru zeci de sesiuni.
- **Anonimat al feedback-ului.** `feedback` nu are `user_id`, iar `registrations.feedback_submitted` doar indica *daca* un participant a trimis feedback, nu *care* recenzie este a lui. Nicio cheie nu leaga cele doua tabele.
