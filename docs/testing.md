# Testare

[Inapoi la README](../README.md)

## 1. Abordare

Prototipul este verificat in doua moduri:

- **Teste automate (pytest)** in folderul `tests/`. Fiecare test porneste aplicatia cu o baza SQLite temporara, noua, populata cu aceleasi date ca `flask seed`, deci testele nu depind unele de altele si nu ating baza de dezvoltare. Cererile sunt trimise prin clientul de test Flask, exact ca dintr-un browser (inclusiv cookie-ul de sesiune). Protectia CSRF este dezactivata doar in configurarea de test (`TestConfig`), ca formularele sa poata fi trimise direct.
- **Verificare manuala in browser** a fluxurilor principale, cu protectia CSRF activa si scripturile Fetch reale.

Rulare:

```bash
pytest -q         
pytest -v tests/test_auth.py   
```

Pe Windows, cu mediul virtual neactivat: `.venv\Scripts\python -m pytest -q`.

## 2. Date de proba

Create de `flask seed` (aceleasi si in teste). Parola tuturor conturilor este `Demo1234!`.

| Tip | Date |
|---|---|
| Conturi | `admin@techpulse.example` (ADMIN), `speaker@techpulse.example` – Radu Ionescu (SPEAKER), `speaker2@techpulse.example` – Elena Dobre (SPEAKER), `student@techpulse.example` – Ana Popescu (PARTICIPANT), `student2@techpulse.example` – Mihai Stan (PARTICIPANT) |
| Sali | Lab 3 – 25 locuri, Lab 2 – 2 locuri, Aula A1 – 80 locuri |
| Categorii | Web, AI, Securitate, DevOps |
| Sesiuni programate (peste 7 zile) | „REST API cu Flask” 10:00–11:30, Lab 3, Radu · „Introducere in MLOps” 10:00–11:00, Aula A1, Elena · „Front-end accesibil cu HTML5” 13:00–14:30, Lab 2, Elena |
| Propunere in asteptare | „Securitate in API-uri”, 60 min, Radu |
| Rezervare existenta | Mihai Stan la „Front-end accesibil cu HTML5” (in Lab 2 mai ramane 1 loc) |

Datele sunt alese ca sa produca situatiile de testat: doua sesiuni la aceeasi ora (suprapunere), o sala cu un singur loc liber (ultimul loc), un speaker care are deja o sesiune la 10:00 (coliziune de speaker).

## 3. Scenarii de test automate si rezultate

Rezultat la ultima rulare: **23 de teste, toate trecute.**

### 3.1. Autentificare si roluri (`test_auth.py`)

| # | Scenariu | Rezultat asteptat | Rezultat |
|---|---|---|---|
| A1 | Inregistrare cont nou, apoi login | `302`, autentificat | Trecut |
| A2 | Inregistrare cu email existent (alte majuscule) | `409`, mesaj „Exista deja un cont” | Trecut |
| A3 | Inregistrare cu nume prea scurt, email invalid, parole diferite | `400` | Trecut |
| A4 | Login cu parola gresita | `401` | Trecut |
| A5 | Login cu `next=https://evil.example` | redirect intern, nu catre site-ul extern | Trecut |
| A6 | Participant deschide `/admin/` si `/admin/proposals` | `403` | Trecut |
| A7 | Vizitator deschide `/my-schedule` | redirect la `/login` | Trecut |
| A8 | Vizitator apeleaza `POST /api/sessions/1/book` | `401` JSON | Trecut |
| A9 | Parola este salvata ca hash, nu in clar | hash `scrypt:` / `pbkdf2:` | Trecut |

### 3.2. Agenda si API (`test_agenda_api.py`)

| # | Scenariu | Rezultat asteptat | Rezultat |
|---|---|---|---|
| G1 | Agenda publica | contine sesiunile `SCHEDULED`, nu si propunerea `PENDING` | Trecut |
| G2 | `GET /api/sessions?level=ADVANCED` | doar „Introducere in MLOps” | Trecut |
| G3 | Filtre invalide (`level=EXPERT`, `category=abc`) | `400` | Trecut |
| G4 | Detalii sesiune existenta / inexistenta | `200` / `404` | Trecut |
| G5 | Ruta `/api/...` inexistenta | `404` in format JSON | Trecut |
| G6 | `GET /` | redirect la `/agenda` | Trecut |

### 3.4. Propuneri si programare (`test_proposals.py`)

| # | Scenariu | Rezultat asteptat | Rezultat |
|---|---|---|---|
| P1 | Speaker trimite o propunere valida | `302`, apare in „Propunerile mele” | Trecut |
| P2 | Propunere fara titlu, durata 5 minute, descriere scurta | `400` | Trecut |
| P3 | Participant deschide formularul de propunere | `403` | Trecut |
| P4 | **Flux end-to-end:** admin aproba „Securitate in API-uri” in Lab 3 la 15:00 → apare in API-ul agendei → Ana rezerva → apare in „Agenda mea” | `302`, prezenta in agenda, `201`, prezenta in pagina | Trecut |
| P5 | Aprobare in Lab 3 la 10:30 (sala ocupata 10:00–11:30) | `409` coliziune de sala | Trecut |
| P6 | Aprobare in Aula A1 la 11:00 (Radu e ocupat 10:00–11:30 in Lab 3) | `409` coliziune de speaker | Trecut |
| P7 | Aprobare cu data in trecut | `400` | Trecut |
| P8 | Respingere fara motiv, apoi cu motiv | `400`, apoi `302` | Trecut |

## 4. Verificare manuala in browser

Server pornit cu `flask seed` + `flask run`, protectia CSRF activa.

| Pas | Observat |
|---|---|
| Agenda, filtru Nivel = Avansat | lista se actualizeaza fara reincarcare: 1 sesiune |
| Login ca Ana → Detalii „Introducere in MLOps” → Rezerva loc | mesaj „Loc rezervat”, locuri libere 80 → 79, buton „Rezervat ✓” |
| Agenda mea → Elibereaza loc (cu confirmare) | randul dispare, mesaj „Locul a fost eliberat” |
| Login ca admin → toate paginile din panou | se incarca toate (`200`) |
| URL inexistent | pagina de eroare `404` |
| Agenda pe latime de telefon (390 px) | fara scroll orizontal |
| Consola browserului | fara erori JavaScript |

## 5. Erori gasite si limitari cunoscute

**Probleme gasite si rezolvate in timpul testarii:**

- Conturile demo foloseau domeniul `.local`, pe care validatorul de email il respinge ca domeniu rezervat, deci login-ul cu ele esua (`400`). Am trecut la `@techpulse.example`.
- Folderul `instance/` nu exista la prima rulare pe un calculator nou; acum este creat automat de `create_app()`.

**Limitari cunoscute ale prototipului:**

- Importul prezentei din CSV, feedback-ul anonim, certificatele si exportul rapoartelor sunt planificate pentru Etapa 4 (tabelele exista deja).
- Nu exista recuperare de parola si nici confirmarea emailului la inregistrare.
- Bootstrap este incarcat din CDN; fara internet paginile functioneaza, dar fara stiluri.
- WTForms 3.3 afiseaza un avertisment de depreciere pentru listele de optiuni date ca tupluri; nu afecteaza functionarea.
