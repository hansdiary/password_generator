import { api } from "./api.js";

const body = document.getElementById("users-body");
const empty = document.getElementById("users-empty");
const notice = document.querySelector(".notice");
const filters = document.getElementById("filters");
const prev = document.getElementById("prev");
const next = document.getElementById("next");
const pageInfo = document.getElementById("page-info");
const dialog = document.getElementById("confirm-dialog");

const STATUS_LABELS = { active: "Actif", pending: "En attente d'activation", disabled: "Désactivé" };
const dateFormat = new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium" });
let page = 1;

function notify(message, isError = false) {
  notice.textContent = message;
  notice.classList.toggle("is-error", isError);
  notice.hidden = !message;
}

function confirmAction(text) {
  document.getElementById("confirm-text").textContent = text;
  dialog.returnValue = "";
  dialog.showModal();
  return new Promise((resolve) => {
    dialog.addEventListener("close", () => resolve(dialog.returnValue === "ok"), { once: true });
  });
}

function cell(text, className) {
  const td = document.createElement("td");
  if (className) td.className = className;
  td.textContent = text;
  return td;
}

function actionButton(label, onClick) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "btn btn-ghost btn-small";
  button.textContent = label;
  button.addEventListener("click", onClick);
  return button;
}

async function runAction(user, path, question, success) {
  if (!(await confirmAction(question))) return;
  try {
    await api(`/users/${user.id}/${path}/`, { method: "POST" });
    notify(success);
    load();
  } catch (error) {
    notify(error.message, true);
  }
}

function row(user) {
  const tr = document.createElement("tr");
  const status = document.createElement("td");
  const badge = document.createElement("span");
  badge.className = `status status-${user.status}`;
  badge.textContent = STATUS_LABELS[user.status] || user.status;
  status.append(badge);

  const actions = document.createElement("td");
  actions.className = "actions";
  if (!user.can_manage) {
    // Son propre compte ou un compte de rang supérieur : aucune action.
  } else if (user.status === "pending") {
    actions.append(actionButton("Renvoyer l'invitation", () => runAction(
      user, "resend-invitation", `Renvoyer une invitation à ${user.email} ? L'ancien lien ne fonctionnera plus.`,
      `Invitation renvoyée à ${user.email}.`)));
  } else if (user.status === "active") {
    actions.append(actionButton("Désactiver", () => runAction(
      user, "deactivate", `Désactiver le compte de ${user.full_name} ? Sa session sera fermée.`,
      `Compte de ${user.full_name} désactivé.`)));
  } else {
    actions.append(actionButton("Réactiver", () => runAction(
      user, "reactivate", `Réactiver le compte de ${user.full_name} ?`,
      `Compte de ${user.full_name} réactivé.`)));
  }

  tr.append(
    cell(user.full_name), cell(user.email), cell(user.role.label), status,
    cell(dateFormat.format(new Date(user.created_at))), actions,
  );
  return tr;
}

async function load() {
  const params = new URLSearchParams({ page: String(page) });
  for (const id of ["search", "role", "status"]) {
    const value = document.getElementById(id).value.trim();
    if (value) params.set(id, value);
  }
  try {
    const data = await api(`/users/?${params}`);
    body.replaceChildren(...data.results.map(row));
    empty.hidden = data.results.length > 0;
    prev.disabled = !data.previous;
    next.disabled = !data.next;
    const pages = Math.max(1, Math.ceil(data.count / 20));
    pageInfo.textContent = `Page ${page} sur ${pages}`;
  } catch (error) {
    notify(error.message, true);
  }
}

let debounce;
filters.addEventListener("input", () => {
  clearTimeout(debounce);
  debounce = setTimeout(() => { page = 1; load(); }, 250);
});
filters.addEventListener("submit", (event) => event.preventDefault());
prev.addEventListener("click", () => { page -= 1; load(); });
next.addEventListener("click", () => { page += 1; load(); });

load();
