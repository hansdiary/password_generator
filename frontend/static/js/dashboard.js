import { api } from "./api.js";

const section = document.getElementById("stats");
try {
  const stats = await api("/users/stats/");
  for (const el of section.querySelectorAll("[data-stat]")) {
    el.textContent = String(stats[el.dataset.stat] ?? "–");
  }
} catch {
  section.hidden = true;
} finally {
  section.setAttribute("aria-busy", "false");
}
