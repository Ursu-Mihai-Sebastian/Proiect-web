"use strict";

const myList = document.querySelector("#my-list");
const scheduleMsg = document.querySelector("#schedule-msg");

myList?.addEventListener("click", async (event) => {
  if (!(event.target instanceof Element)) return;
  const button = event.target.closest(".cancel-btn");
  if (!button || !myList.contains(button)) return;

  if (!window.confirm(`Sigur doriti sa eliberati locul la „${button.dataset.title}”?`)) return;

  button.disabled = true;
  const { ok, data } = await apiPost(`/api/sessions/${button.dataset.id}/cancel`);
  if (ok) {
    button.closest("li")?.remove();
    showMessage(scheduleMsg, data.message, "success");
    if (myList.children.length === 0) {
      const p = document.createElement("p");
      p.textContent = "Nu mai ai nicio rezervare.";
      myList.replaceWith(p);
    }
  } else {
    button.disabled = false;
    showMessage(scheduleMsg, data.error || "Anularea nu a putut fi efectuata.", "danger");
  }
});
