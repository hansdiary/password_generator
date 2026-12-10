import { api, setBusy, showError } from "./api.js";

const form = document.getElementById("login-form");
const errorBox = form.querySelector(".form-error");
const submit = form.querySelector("button[type=submit]");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  showError(errorBox, "");
  const email = form.email.value.trim();
  const password = form.password.value;
  if (!email || !password) {
    showError(errorBox, "Saisissez votre email et votre mot de passe.");
    return;
  }
  setBusy(submit, true);
  try {
    await api("/auth/login/", { method: "POST", body: { email, password } });
    window.location.assign("/");
  } catch (error) {
    form.password.value = "";
    showError(errorBox, error.message);
    setBusy(submit, false);
  }
});
