// Keeps the total right when the number of seats changes. The server computes it again.
const checkout = document.querySelector("[data-price]");
const seats = checkout?.querySelector("[name=seats]");
const total = checkout?.querySelector(".satim-amount bdi");
if (seats && total) {
  const english = checkout.dataset.language === "en";
  const show = () => {
    const amount = Number(checkout.dataset.price) * Number(seats.value);
    const text = amount.toLocaleString("en", { minimumFractionDigits: 2 });
    total.textContent =
      (english ? text : text.replaceAll(",", "\u00a0").replace(".", ",")) + "\u00a0DZD";
  };
  seats.addEventListener("change", show);
  show();
}
