// Client HTTP de l'API : cookie de session, en-tête CSRF, erreurs normalisées.

function readCookie(name) {
  const prefix = `${name}=`;
  for (const part of document.cookie.split(";")) {
    const cookie = part.trim();
    if (cookie.startsWith(prefix)) return decodeURIComponent(cookie.slice(prefix.length));
  }
  return "";
}

function csrfToken() {
  // En production le cookie porte le préfixe __Host-.
  return readCookie("__Host-csrftoken") || readCookie("csrftoken");
}

export class ApiError extends Error {
  constructor(status, data) {
    super(data?.detail || "Le serveur n'a pas pu traiter la demande. Réessayez.");
    this.status = status;
    this.code = data?.code || "error";
    this.fields = data?.fields || {};
  }
}

export async function api(path, { method = "GET", body } = {}) {
  const options = { method, credentials: "same-origin", headers: { Accept: "application/json" } };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  if (method !== "GET") options.headers["X-CSRFToken"] = csrfToken();

  let response;
  try {
    response = await fetch(`/api/v1${path}`, options);
  } catch {
    throw new ApiError(0, { detail: "Connexion au serveur impossible. Vérifiez votre réseau." });
  }

  let data = null;
  if (response.status !== 204) {
    try { data = await response.json(); } catch { data = null; }
  }
  if (response.status === 403 && data?.code === "not_authenticated") {
    window.location.assign("/login/");
  }
  if (!response.ok) throw new ApiError(response.status, data);
  return data;
}

export function showError(element, message) {
  element.textContent = message;
  element.hidden = !message;
}

export function applyFieldErrors(form, fields) {
  form.querySelectorAll(".field-error").forEach((el) => { el.textContent = ""; });
  form.querySelectorAll("[aria-invalid]").forEach((el) => el.removeAttribute("aria-invalid"));
  for (const [name, messages] of Object.entries(fields || {})) {
    const target = form.querySelector(`.field-error[data-for="${name}"]`);
    const input = form.querySelector(`[name="${name}"]`);
    if (target) target.textContent = [].concat(messages).join(" ");
    if (input) input.setAttribute("aria-invalid", "true");
  }
}

export function setBusy(button, busy) {
  button.disabled = busy;
  button.setAttribute("aria-busy", String(busy));
}
