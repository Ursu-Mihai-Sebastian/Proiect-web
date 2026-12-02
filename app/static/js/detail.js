"use strict";

const bookBtn = document.querySelector("#book-btn");
const bookMsg = document.querySelector("#book-msg");
const seatsEl = document.querySelector("#seats-left");

bookBtn?.addEventListener("click", async () => {
  bookBtn.disabled = true;
  const { ok, status, data } = await apiPost(`/api/sessions/${bookBtn.dataset.id}/book`);

  if (ok) {
    seatsEl.textContent = String(data.seats_left);
    bookBtn.textContent = "Rezervat ✓";
    showMessage(bookMsg, `${data.message} Sesiunea a fost adaugata in „Agenda mea”.`, "success");
    return;
  }

  showMessage(bookMsg, data.error || "Rezervarea nu a putut fi efectuata.", status === 409 ? "warning" : "danger");
  if (status === 401) window.location.href = `/login?next=${encodeURIComponent(location.pathname)}`;
  if (status === 400 || status === 0) bookBtn.disabled = false;
});
