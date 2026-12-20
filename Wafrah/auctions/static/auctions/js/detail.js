// Countdown
(function () {
  const box = document.querySelector("[data-countdown]");
  if (!box) return;

  const target = new Date(box.dataset.countdown).getTime();
  const output = box.querySelector("[data-countdown-value]");
  const pad = (n) => String(n).padStart(2, "0");
  let timer = null;

  function tick() {
    const left = Math.floor((target - Date.now()) / 1000);
    if (left <= 0) {
      output.textContent = "00:00:00";
      clearInterval(timer);
      setTimeout(() => window.location.reload(), 1500);
      return;
    }
    const days = Math.floor(left / 86400);
    const hours = Math.floor((left % 86400) / 3600);
    const minutes = Math.floor((left % 3600) / 60);
    const seconds = left % 60;
    output.textContent = (days ? days + " يوم " : "") + pad(hours) + ":" + pad(minutes) + ":" + pad(seconds);
  }

  tick();
  timer = setInterval(tick, 1000);
})();

// Gallery thumbnails
(function () {
  const main = document.querySelector("[data-gallery-main]");
  const thumbs = document.querySelectorAll("[data-gallery-thumb]");
  if (!main) return;

  thumbs.forEach((thumb) => {
    thumb.addEventListener("click", () => {
      main.src = thumb.dataset.galleryThumb;
      thumbs.forEach((item) => item.classList.remove("is-active"));
      thumb.classList.add("is-active");
    });
  });
})();

// Quick bid buttons
(function () {
  const buttons = document.querySelectorAll(".quick-bid");
  if (!buttons.length) return;

  const input = buttons[0].closest("form").querySelector('[name="amount"]');
  if (!input) return;

  const select = (active) => {
    buttons.forEach((button) => button.setAttribute("aria-pressed", button === active));
  };

  buttons.forEach((button) => {
    button.addEventListener("click", () => {
      input.value = button.dataset.amount;
      select(button);
      input.focus();
    });
  });

  // Typing clears the selection
  input.addEventListener("input", () => select(null));
})();