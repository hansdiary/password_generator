import { api } from "./api.js";

document.getElementById("logout-btn")?.addEventListener("click", async () => {
  try { await api("/auth/logout/", { method: "POST" }); } finally { window.location.assign("/login/"); }
});
