// Read the override before the first paint. Existing chats use their old storage key.
document.documentElement.dataset.theme =
  localStorage.getItem("compass.appearance") === "light" ? "light" : "dark";

const root = document.documentElement;
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
function syncMotion() {
  root.classList.toggle(
    "still",
    reduced.matches ||
      navigator.connection?.saveData ||
      localStorage.getItem("compass.motion") === "off",
  );
}
syncMotion();
