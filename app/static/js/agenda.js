"use strict";

const filters = document.querySelector("#filters");
const list = document.querySelector("#session-list");
const statusEl = document.querySelector("#agenda-status");

function formatTime(iso) {
  return iso.slice(11, 16);
}

function formatDay(iso) {
  return `${iso.slice(8, 10)}.${iso.slice(5, 7)}`;
}

function seatsLabel(left) {
  if (left === 0) return "Complet";
  return left === 1 ? "1 loc liber" : `${left} locuri libere`;
}

function renderCard(s) {
  const li = document.createElement("li");
  li.className = "card session-card";
  li.dataset.id = String(s.id);

  const body = document.createElement("div");
  body.className = "card-body d-flex flex-wrap gap-3 align-items-center";

  const time = document.createElement("div");
  time.className = "session-time text-center";
  for (const [text, cls] of [[formatTime(s.start_time), "fw-bold"], [formatTime(s.end_time), "small text-secondary"], [formatDay(s.start_time), "small text-secondary"]]) {
    const d = document.createElement("div");
    d.className = cls;
    d.textContent = text;
    time.append(d);
  }

  const info = document.createElement("div");
  info.className = "flex-grow-1";
  const title = document.createElement("h3");
  title.className = "h5 mb-1";
  title.textContent = s.title;
  const meta = document.createElement("p");
  meta.className = "small text-secondary mb-2";
  meta.textContent = `${s.room} · ${s.category} · ${s.level_label} · ${s.speaker}`;
  const seats = document.createElement("span");
  seats.className = `badge seats ${s.seats_left === 0 ? "text-bg-danger" : "text-bg-light border"}`;
  seats.textContent = seatsLabel(s.seats_left);
  info.append(title, meta, seats);

  const link = document.createElement("a");
  link.className = "btn btn-outline-primary";
  link.href = window.TP.detailUrl + s.id;
  link.textContent = "Detalii";
  link.setAttribute("aria-label", `Detalii despre ${s.title}`);

  body.append(time, info, link);
  li.append(body);
  return li;
}

async function loadSessions() {
  const params = new URLSearchParams(new FormData(filters));
  for (const [key, value] of [...params]) if (!value) params.delete(key);
  statusEl.textContent = "Se incarca...";
  try {
    const response = await fetch(`/api/sessions?${params}`, { headers: { Accept: "application/json" } });
    const data = await response.json();
    if (!response.ok || !Array.isArray(data.sessions)) throw new Error(data.error || `HTTP ${response.status}`);
    list.replaceChildren(...data.sessions.map(renderCard));
    statusEl.textContent = data.sessions.length === 0 ? "Nicio sesiune nu corespunde filtrelor." : `${data.sessions.length} sesiuni`;
  } catch (error) {
    statusEl.textContent = "Agenda nu a putut fi incarcata. Incearca din nou.";
    console.error(error);
  }
}

filters?.addEventListener("change", loadSessions);
filters?.addEventListener("reset", () => setTimeout(loadSessions, 0));
