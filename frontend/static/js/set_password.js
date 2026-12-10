import { api, setBusy, showError } from "./api.js";

const sections = {
  loading: document.getElementById("sp-loading"),
  invalid: document.getElementById("sp-invalid"),
  form: document.getElementById("sp-form-wrap"),
  done: document.getElementById("sp-done"),
};
const form = document.getElementById("sp-form");
const errorBox = form.querySelector(".form-error");
const submit = form.querySelector("button[type=submit]");

function show(name) {
  for (const [key, el] of Object.entries(sections)) el.hidden = key !== name;
}

// Le token est lu dans le fragment puis retiré de la barre d'adresse et de l'historique.
const token = new URLSearchParams(window.location.hash.slice(1)).get("token") || "";
history.replaceState(null, "", window.location.pathname);

async function init() {
  if (!token) { show("invalid"); return; }
  try {
    const info = await api("/invitations/verify/", { method: "POST", body: { token } });
    document.getElementById("sp-name").textContent = info.full_name;
    document.getElementById("sp-email").textContent = info.email;
    show("form");
    form.password.focus();
  } catch {
    show("invalid");
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  showError(errorBox, "");
  const password = form.password.value;
  const confirm = form.password_confirm.value;
  if (password.length < 12) { showError(errorBox, "Le mot de passe doit contenir au moins 12 caractères."); return; }
  if (password !== confirm) { showError(errorBox, "Les deux mots de passe ne correspondent pas."); return; }

  setBusy(submit, true);
  try {
    await api("/invitations/accept/", { method: "POST", body: { token, password, password_confirm: confirm } });
    form.reset();
    show("done");
  } catch (error) {
    if (error.code === "invalid_invitation") { show("invalid"); return; }
    const fieldMessages = Object.values(error.fields || {}).flat();
    showError(errorBox, fieldMessages.length ? fieldMessages.join(" ") : error.message);
    setBusy(submit, false);
  }
});

init();
