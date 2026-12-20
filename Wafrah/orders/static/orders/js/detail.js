// Payment deadline countdown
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
    const hours = Math.floor(left / 3600);
    const minutes = Math.floor((left % 3600) / 60);
    const seconds = left % 60;
    output.textContent = pad(hours) + ":" + pad(minutes) + ":" + pad(seconds);
  }

  tick();
  timer = setInterval(tick, 1000);
})();