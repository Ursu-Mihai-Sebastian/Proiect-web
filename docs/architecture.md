# Arhitectura Aplicatiei

[Inapoi la README](../README.md)

## 1. Structura Generala

Aplicatia are o arhitectura Client-Server pe trei niveluri:

- **Client (Frontend):** Pagini HTML5 randate pe server din sabloane Jinja2, stilizate cu Bootstrap 5.3. Actiunile dinamice (filtrarea agendei, rezervarea si anularea unui loc) sunt trimise prin Fetch API, fara reincarcarea paginii.
- **Server (Backend in Python / Flask):** Primeste cererile HTTP, verifica autentificarea, rolul si token-ul CSRF, valideaza datele si aplica regulile de business (capacitate, suprapuneri, coliziuni de sala si speaker).
- **Persistenta (SQLite):** Fisierul `instance/techpulse.db`, accesat exclusiv prin SQLAlchemy ORM.

## 2. Diagrama Arhitecturala

```mermaid
flowchart TB
    subgraph Frontend
        UI["Pagini HTML<br/>Jinja2, BS5"]
        FETCH["Fetch API<br/>JSON / JS"]
    end

    subgraph Backend
        GUARD["Securitate<br/>Login, CSRF"]
        BP["Blueprints<br/>4 module"]
        SRV["Servicii<br/>booking,<br/>scheduling"]
        ERR["Erori<br/>HTML / JSON"]
        ORM["Modele ORM<br/>models.py"]
        CSV["CSV (Et. 4)<br/>Import/Export"]

        GUARD --> BP
        BP --> SRV
        BP --> ERR
        SRV --> ORM
        BP --> ORM
        CSV -.-> ORM
    end

    DB["Baza SQLite<br/>techpulse.db"]

    UI -->|HTML / POST| GUARD
    FETCH -->|JSON| GUARD
    ORM <-->|SQL| DB

    style Frontend fill:#fdf4ff,stroke:#d946ef,stroke-width:1px
    style Backend fill:#ecfdf5,stroke:#10b981,stroke-width:1px
```
    
## 3. Componente Implementate

### 3.1. Frontend

| Pagina | Ruta | Sablon | Script |
|---|---|---|---|
| Agenda publica | `/agenda` | `agenda/agenda.html` | `agenda.js` – filtrare prin `GET /api/sessions` |
| Detalii sesiune | `/agenda/<id>` | `agenda/detail.html` | `detail.js` – rezervare prin `POST /api/sessions/<id>/book` |
| Agenda mea | `/my-schedule` | `agenda/my_schedule.html` | `my_schedule.js` – anulare prin `POST /api/sessions/<id>/cancel` |
| Inregistrare / Autentificare | `/register`, `/login` | `auth/*.html` | – (formulare clasice) |
| Propunerile mele / Propunere noua | `/proposals`, `/proposals/new` | `proposals/*.html` | – |
| Panou admin | `/admin/`, `/admin/proposals`, `/admin/rooms`, `/admin/categories`, `/admin/users` | `admin/*.html` | `api.js` – confirmare inainte de stergere |

- **`base.html`** contine meniul adaptat rolului (`PARTICIPANT`, `SPEAKER`, `ADMIN`), zona de mesaje flash cu `aria-live`, link „Sari la continut” si meta-tag-ul `csrf-token` citit de JavaScript.
- **`_macros.html`** genereaza campurile de formular cu eticheta, mesaj de eroare legat prin `aria-describedby` si `aria-invalid`.
- **`api.js`** este modulul comun: functia `apiPost(url)` trimite cererea cu antetul `X-CSRFToken`, interpreteaza raspunsul JSON si trateaza erorile de retea; `showMessage()` afiseaza mesajele cu `textContent` (nu `innerHTML`), ca textul venit de la server sa nu poata injecta HTML.

### 3.2. Backend

- **`create_app()` (`app/__init__.py`):** creeaza aplicatia, incarca setarile din `config.py`, initializeaza extensiile, inregistreaza cele 4 blueprint-uri si handler-ele de eroare, apoi creeaza tabelele daca nu exista.
- **Blueprints (`app/routes/`):**
  - `auth` – inregistrare, login, logout; redirect-ul `next` este acceptat doar pentru adrese interne.
  - `agenda` – paginile agendei si API-ul JSON pentru filtrare, rezervare si anulare.
  - `proposals` – propunerile speakerului si evaluarea lor de catre admin.
  - `admin` – statistici, sali, categorii, roluri.
- **Control acces:** decoratorul `role_required(*roluri)` cere autentificare si raspunde cu `403` daca rolul nu este permis. Pentru rutele `/api/*`, un utilizator neautentificat primeste JSON `401`, nu redirect.
- **Validare:** formularele sunt clase WTForms (lungimi, intervale numerice, email, valori din liste fixe). Daca validarea esueaza, pagina se reafiseaza cu erorile langa campuri si cod `400`. Parametrii API-ului (`category`, `level`) sunt verificati manual si produc `400` cu mesaj JSON.
- **Tratarea erorilor:** pentru `400, 403, 404, 405, 413, 500` si erorile CSRF exista un singur handler care intoarce JSON `{ok: false, error}` pe rutele `/api/*` si pagina `errors/error.html` in rest.

### 3.3. Servicii de Business (`app/services/`)

Logica este separata de rute, ca sa poata fi testata si refolosita. Serviciile arunca `ServiceError(mesaj, status)`, iar ruta transforma eroarea in raspuns JSON sau HTML cu acelasi cod.

- **`booking.py`**
  - `book_seat(user, session)`: sesiunea trebuie sa fie `SCHEDULED` (altfel `404`) si sa nu fi inceput (`400`); refuza rezervarea dubla (`409`), sala plina (`409`) si suprapunerea cu alte rezervari ale aceluiasi participant (`400`). Daca exista un rand `CANCELLED`, il reactiveaza.
  - `cancel_seat(user, session)`: doar rezervari active (`404`) si doar inainte de inceput (`400`).
- **`scheduling.py`**
  - `approve_proposal(session, room, start)`: doar propuneri `PENDING`, ora de start in viitor (`400`); calculeaza ora de final din durata si verifica intervalele cu regula `start_a < end_b si start_b < end_a` pentru sala si pentru speaker (`409`). La succes copiaza capacitatea salii in `max_capacity`.
  - `reject_proposal(session, reason)`: motiv obligatoriu (minimum 5 caractere).

### 3.4. Persistenta

Mecanismul de persistenta este descris in [data-model.md](data-model.md#4-mecanismul-de-persistenta). Pe scurt: SQLite cu chei externe activate si tranzactii `BEGIN IMMEDIATE`, astfel incat doua rezervari simultane pentru ultimul loc nu pot reusi amandoua.

## 4. Comunicarea dintre Componente

### 4.1. Formulare clasice (POST → Redirect → GET)

Login, inregistrare, propuneri si operatiile din panoul admin sunt formulare HTML care includ un camp ascuns `csrf_token`. La succes serverul raspunde cu `302` si un mesaj flash, ca reincarcarea paginii sa nu retrimita formularul. La eroare raspunde direct cu pagina si codul potrivit (`400`, `401`, `409`).

### 4.2. Apeluri Fetch (JSON)

Exemplu: rezervarea unui loc.

```mermaid
sequenceDiagram
    actor P as Participant
    participant JS as detail.js
    participant R as Ruta /api/sessions/id/book
    participant S as booking.book_seat
    participant DB as SQLite

    P->>JS: click „Rezerva loc”
    JS->>R: POST + antet X-CSRFToken + cookie sesiune
    R->>R: CSRF valid? autentificat? rol PARTICIPANT?
    R->>S: book_seat(current_user, sesiune)
    S->>DB: BEGIN IMMEDIATE, numara rezervarile active, verifica suprapuneri
    alt loc disponibil
        S->>DB: INSERT / reactivare rezervare, COMMIT
        R-->>JS: 201 {ok: true, message, seats_left}
        JS-->>P: actualizeaza locurile libere si butonul
    else sala plina / deja rezervat / suprapunere
        S-->>R: ServiceError(mesaj, 409 sau 400)
        R-->>JS: 409/400 {ok: false, error}
        JS-->>P: afiseaza mesajul de eroare
    end
```

Identitatea utilizatorului vine intotdeauna din sesiunea server-side (`current_user`), niciodata dintr-un camp trimis de client.

## 5. Structura de Directoare

```text
Proiect-web/
├── app/
│   ├── __init__.py          # create_app, erori, context
│   ├── config.py            # Config si TestConfig
│   ├── extensions.py        # db, login_manager, csrf, setari SQLite
│   ├── models.py            # User, Room, Category, Session, Registration, Feedback, Certificate
│   ├── decorators.py        # role_required
│   ├── cli.py               # flask seed
│   ├── services/            # booking.py, scheduling.py
│   ├── routes/              # auth.py, agenda.py, proposals.py, admin.py
│   ├── templates/           # base.html, _macros.html, auth/, agenda/, proposals/, admin/, errors/
│   └── static/
│       ├── css/app.css
│       └── js/              # api.js, agenda.js, detail.js, my_schedule.js
├── instance/                # techpulse.db (generat local, exclus din Git)
├── tests/                   # teste pytest
├── docs/
├── requirements.txt
└── .env.example
```
