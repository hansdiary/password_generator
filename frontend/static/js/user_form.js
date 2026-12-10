import { api, applyFieldErrors, setBusy, showError } from "./api.js";

const form = document.getElementById("user-form");
const roleSelect = document.getElementById("role");
const errorBox = form.querySelector(".form-error");
const submit = form.querySelector("button[type=submit]");

async function loadRoles() {
  try {
    const roles = await api("/roles/");
    const placeholder = new Option("Choisir un rôle", "");
    roleSelect.replaceChildren(placeholder, ...roles.map((role) => new Option(role.label, role.code)));
    const employee = roles.find((role) => role.code === "EMPLOYEE");
    if (employee) roleSelect.value = employee.code;
  } catch (error) {
    showError(errorBox, error.message);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  showError(errorBox, "");
  applyFieldErrors(form, {});
  const payload = {
    full_name: form.full_name.value.trim(),
    email: form.email.value.trim(),
    role: roleSelect.value,
  };
  const missing = {};
  if (!payload.full_name) missing.full_name = "Saisissez le nom complet.";
  if (!payload.email) missing.email = "Saisissez l'adresse email.";
  if (!payload.role) missing.role = "Choisissez un rôle.";
  if (Object.keys(missing).length) { applyFieldErrors(form, missing); return; }

  setBusy(submit, true);
  try {
    const user = await api("/users/", { method: "POST", body: payload });
    document.getElementById("created-email").textContent = user.email;
    form.hidden = true;
    document.getElementById("created").hidden = false;
  } catch (error) {
    applyFieldErrors(form, error.fields);
    if (!error.fields || !Object.keys(error.fields).length) showError(errorBox, error.message);
    setBusy(submit, false);
  }
});

loadRoles();
