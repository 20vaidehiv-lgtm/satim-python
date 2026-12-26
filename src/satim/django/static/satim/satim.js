for (const button of document.querySelectorAll("[data-satim-print]")) {
  button.hidden = false;
  button.addEventListener("click", () => window.print());
}
