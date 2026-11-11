(function () {
  const input = document.getElementById("q");
  const chips = document.querySelectorAll(".chips [data-cat]");
  const cards = document.querySelectorAll("[data-product]");
  const empty = document.getElementById("empty");
  if (!input || !cards.length) return;

  let category = "all";

  function apply() {
    const term = (input.value || "").trim().toLowerCase();
    let shown = 0;
    cards.forEach(function (el) {
      const okCat = category === "all" || el.getAttribute("data-category") === category;
      const hay = (el.getAttribute("data-search") || "").toLowerCase();
      const okQ = !term || hay.indexOf(term) !== -1;
      const on = okCat && okQ;
      el.hidden = !on;
      if (on) shown += 1;
    });
    if (empty) empty.hidden = shown !== 0;
  }

  input.addEventListener("input", apply);
  chips.forEach(function (btn) {
    btn.addEventListener("click", function () {
      category = btn.getAttribute("data-cat") || "all";
      chips.forEach(function (b) { b.classList.toggle("is-on", b === btn); });
      apply();
    });
  });
})();
