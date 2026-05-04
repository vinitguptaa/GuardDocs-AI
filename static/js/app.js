const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";

function secureFetch(url, options = {}) {
  const headers = new Headers(options.headers || {});
  if (!headers.has("X-CSRFToken")) headers.set("X-CSRFToken", csrfToken);
  if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  return fetch(url, { ...options, headers });
}

const themeToggle = document.getElementById("themeToggle");
const savedTheme = localStorage.getItem("guardian-theme");
if (savedTheme) document.documentElement.dataset.theme = savedTheme;
themeToggle?.addEventListener("click", () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  localStorage.setItem("guardian-theme", next);
});
