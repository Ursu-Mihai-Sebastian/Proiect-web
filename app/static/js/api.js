"use strict";

const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content ?? "";

async function apiPost(url) {
  try {
    const response = await fetch(url, {
      method: "POST",
      headers: { "X-CSRFToken": csrfToken, Accept: "application/json" },
    });
    let data = {};
    try {
      data = await response.json();
    } catch {
      data = { error: "Raspuns neasteptat de la server." };
    }
    return { ok: response.ok, status: response.status, data };
  } catch {
    return { ok: false, status: 0, data: { error: "Nu s-a putut contacta serverul. Verifica conexiunea." } };
  }
}

function showMessage(container, text, kind) {
  if (!container) return;
  const div = document.createElement("div");
  div.className = `alert alert-${kind} mb-0`;
  div.textContent = text;
  container.replaceChildren(div);
}

document.addEventListener("submit", (event) => {
  const form = event.target;
  if (form instanceof HTMLFormElement && form.dataset.confirm && !window.confirm(form.dataset.confirm)) {
    event.preventDefault();
  }
});
