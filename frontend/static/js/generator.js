import { api, setBusy, showError } from "./api.js";

const form = document.getElementById("gen-form");
const lengthInput = document.getElementById("length");
const lengthValue = document.getElementById("length-value");
const errorBox = form.querySelector(".form-error");
const submit = form.querySelector("button[type=submit]");
const list = document.getElementById("pw-list");
const empty = document.getElementById("pw-empty");
const strength = document.getElementById("strength");

lengthInput.addEventListener("input", () => { lengthValue.textContent = lengthInput.value; });

// Colore chiffres et symboles pour une lecture sans erreur. Construction par
// nœuds DOM (jamais innerHTML) : le contenu n'est jamais interprété comme HTML.
function renderPassword(password) {
  const fragment = document.createDocumentFragment();
  for (const char of password) {
    if (/[0-9]/.test(char)) {
      const span = document.createElement("span");
      span.className = "cls-digit";
      span.textContent = char;
      fragment.append(span);
    } else if (/[^A-Za-z]/.test(char)) {
      const span = document.createElement("span");
      span.className = "cls-symbol";
      span.textContent = char;
      fragment.append(span);
    } else {
      fragment.append(char);
    }
  }
  return fragment;
}

async function copy(button, password) {
  try {
    await navigator.clipboard.writeText(password);
    button.textContent = "Copié";
    button.dataset.copied = "true";
    setTimeout(() => { button.textContent = "Copier"; button.dataset.copied = "false"; }, 2000);
  } catch {
    button.textContent = "Copie impossible";
  }
}

function render(data) {
  list.replaceChildren();
  data.passwords.forEach((password, index) => {
    const item = document.createElement("li");
    item.className = "pw-item";
    const value = document.createElement("span");
    value.className = "pw-value";
    value.append(renderPassword(password));
    const button = document.createElement("button");
    button.type = "button";
    button.className = "btn btn-ghost btn-small copy-btn";
    button.textContent = "Copier";
    button.setAttribute("aria-label", `Copier le mot de passe ${index + 1}`);
    button.addEventListener("click", () => copy(button, password));
    item.append(value, button);
    list.append(item);
  });
  strength.dataset.score = String(data.strength.score);
  document.getElementById("strength-label").textContent = data.strength.label;
  document.getElementById("strength-bits").textContent = `${data.strength.entropy_bits} bits d'entropie`;
  strength.hidden = false;
  empty.hidden = true;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  showError(errorBox, "");
  const payload = {
    length: Number(lengthInput.value),
    uppercase: form.uppercase.checked,
    lowercase: form.lowercase.checked,
    digits: form.digits.checked,
    special: form.special.checked,
    exclude_ambiguous: form.exclude_ambiguous.checked,
    count: Number(form.count.value) || 1,
  };
  if (!payload.uppercase && !payload.lowercase && !payload.digits && !payload.special) {
    showError(errorBox, "Cochez au moins un type de caractères.");
    return;
  }
  setBusy(submit, true);
  try {
    render(await api("/generator/passwords/", { method: "POST", body: payload }));
  } catch (error) {
    const fieldMessages = Object.values(error.fields || {}).flat();
    showError(errorBox, fieldMessages.length ? fieldMessages.join(" ") : error.message);
  } finally {
    setBusy(submit, false);
  }
});
