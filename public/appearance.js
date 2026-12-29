// Read the override before the first paint. Existing chats use their old storage key.
document.documentElement.dataset.theme =
  localStorage.getItem("compass.appearance") === "light" ? "light" : "dark";
