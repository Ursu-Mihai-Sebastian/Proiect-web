# Testare

[Inapoi la README](../README.md)

## 1. Abordare

Prototipul este verificat in doua moduri:

- **Teste automate (pytest)** in folderul `tests/`. Fiecare test porneste aplicatia cu o baza SQLite temporara, noua, populata cu aceleasi date ca `flask seed`, deci testele nu depind unele de altele si nu ating baza de dezvoltare. Cererile sunt trimise prin clientul de test Flask, exact ca dintr-un browser (inclusiv cookie-ul de sesiune). Protectia CSRF este dezactivata doar in configurarea de test (`TestConfig`), ca formularele sa poata fi trimise direct.
- **Verificare manuala in browser** a fluxurilor principale, cu protectia CSRF activa si scripturile Fetch reale.

Rulare:

```bash
pytest -q          # toate testele
pytest -v tests/test_booking.py   # un singur fisier, cu detalii
```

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

Rezultat la ultima rulare: **39 de teste, toate trecute** (vezi sectiunea 6 pentru rerularea din 2 decembrie 2026).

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

### 3.3. Rezervari (`test_booking.py`, `test_concurrency.py`)

| # | Scenariu | Rezultat asteptat | Rezultat |
|---|---|---|---|
| R1 | Rezervare la „REST API cu Flask” | `201`, `seats_left = 24` | Trecut |
| R2 | A doua rezervare la aceeasi sesiune | `409` | Trecut |
| R3 | Ana ia ultimul loc din Lab 2, apoi un cont nou incearca | `201`, apoi `409` „locurile s-au epuizat” | Trecut |
| R4 | Rezervare la doua sesiuni care incep amandoua la 10:00 | a doua: `400` (suprapunere) | Trecut |
| R5 | Rezervare la propunerea `PENDING` / la ID inexistent | `404` | Trecut |
| R6 | Anulare, apoi rezervare din nou | `200`, `201`; un singur rand in baza (reactivat) | Trecut |
| R7 | Anulare fara rezervare | `404` | Trecut |
| R8 | Anulare dupa inceperea sesiunii | `400` | Trecut |
| R9 | Speaker incearca sa rezerve | `403` | Trecut |
| R10 | Doi participanti cer ultimul loc in acelasi moment (2 fire de executie) | unul `201`, celalalt `409`; sala nu e depasita | Trecut |

Testul R10 a fost verificat si invers: daca tranzactia porneste cu `BEGIN` simplu in loc de `BEGIN IMMEDIATE`, testul pica, deci chiar detecteaza problema.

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

### 3.5. Administrare (`test_admin.py`)

| # | Scenariu | Rezultat asteptat | Rezultat |
|---|---|---|---|
| D1 | Adaugare sala „Lab 9”, apoi din nou acelasi nume | `302`, apoi `409` | Trecut |
| D2 | Sala cu capacitate 0 | `400` | Trecut |
| D3 | Stergerea salii Lab 3 (folosita) | sala ramane in lista | Trecut |
| D4 | Schimbarea rolului lui Mihai in SPEAKER | rol actualizat in baza | Trecut |
| D5 | Adminul isi elimina propriul rol | refuzat, ramane ADMIN | Trecut |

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
- Prima varianta a testului R10 se bloca: ambele fire faceau o interogare inainte de sincronizare, iar primul pastra lacatul de scriere. Testul a fost corectat; codul aplicatiei nu a necesitat modificari.

**Limitari cunoscute ale prototipului:**

- Importul prezentei din CSV, feedback-ul anonim, certificatele si exportul rapoartelor sunt planificate pentru Etapa 4 (tabelele exista deja).
- Fiecare tranzactie porneste cu `BEGIN IMMEDIATE`, deci cererile care scriu sau citesc se executa una dupa alta. Pentru numarul de utilizatori al unei conferinte studentesti este suficient; la trafic mare ar fi nevoie de o baza ca PostgreSQL.
- Orele sunt salvate fara fus orar (ora serverului).
- Nu exista recuperare de parola si nici confirmarea emailului la inregistrare.
- Bootstrap este incarcat din CDN; fara internet paginile functioneaza, dar fara stiluri.
- WTForms 3.3 afiseaza un avertisment de depreciere pentru listele de optiuni date ca tupluri; nu afecteaza functionarea.

## 6. Rerulare si clarificari dupa integrarea cu `main` (2 decembrie 2026)

La 2 decembrie 2026 au fost rulate separat testele pentru rezervari, concurenta si administrare, apoi intreaga suita:

| Rulare | Rezultat |
|---|---|
| `test_booking.py`, `test_concurrency.py`, `test_admin.py` | **16 passed, 2 warnings in 16.21s** |
| Toata suita (`pytest -q`) | **39 passed, 4 warnings in 30.15s** |

Nu au fost raportate teste esuate. Avertismentele sunt `DeprecationWarning` din WTForms, descrise la sectiunea 5. Verificarile manuale din sectiunea 4 nu au fost repetate la aceasta data.

### 6.1. Precizari despre testele din `test_booking.py`, `test_concurrency.py` si `test_admin.py`

- Numarul de teste din fisierele curente este: 10 in `test_booking.py`, 1 in `test_concurrency.py` si 5 in `test_admin.py` (16 in total). Testul pentru concurenta este separat de cele 10 teste de booking; al zecelea test din `test_booking.py` verifica faptul ca un speaker nu poate rezerva un loc (`403`).
- Randul R5 din tabel reuneste doua functii de test (`test_pending_session_cannot_be_booked` si `test_unknown_session_returns_404`). De aceea, cele 11 teste din `test_booking.py` si `test_concurrency.py` sunt prezentate pe 10 randuri (R1–R10).
- Testul de concurenta (R10) din `test_concurrency.py` foloseste doua thread-uri sincronizate cu `threading.Barrier` si apeleaza direct functia `book_seat()`, nu ruta HTTP. Verifica un rezultat `201`, unul `409` si exact doua inregistrari active in Lab 2: rezervarea initiala a lui Mihai si cea castigatoare. Acest test verifica mecanismul de concurenta in configuratia curenta cu `BEGIN IMMEDIATE`. Verificarea experimentala cu `BEGIN` simplu, mentionata in istoricul testarii din sectiunea 3.3, nu a fost repetata in rerularea din 2 decembrie 2026.
- Testul `test_cancel_frees_seat_and_rebook_reuses_row` (R6) verifica raspunsul `200` la anulare, `201` la re-rezervare si faptul ca ramane un singur rand `Registration`. Nu verifica printr-o asertiune separata valoarea `seats_left` imediat dupa anulare.
- La R3, testul verifica doar ca mesajul de eroare contine cuvantul „locuri”, nu textul complet „locurile s-au epuizat”.
- Testul `test_room_in_use_is_not_deleted` (D3) verifica faptul ca „Lab 3” ramane afisata in `/admin/rooms` dupa incercarea de stergere. Nu verifica separat codul HTTP al cererii de stergere sau textul mesajului de eroare.

### 6.2. Acoperire care nu este verificata de testele curente

Nu exista teste dedicate pentru:

- un participant care incearca sa trimita `POST /admin/users/<id>/role`. Ruta este protejata in cod cu `@role_required("ADMIN")` in `app/routes/admin.py`, dar nu exista un test explicit care sa verifice pentru acest endpoint raspunsul `403` si faptul ca rolul utilizatorului ramane neschimbat;
- transmiterea unui rol invalid, de exemplu `SUPERUSER`, catre ruta de schimbare a rolului;
- doua cereri concurente de rezervare trimise de acelasi utilizator pentru aceeasi sesiune.

Aceste scenarii reprezinta posibile completari ale suitei, nu defecte demonstrate ale aplicatiei.
