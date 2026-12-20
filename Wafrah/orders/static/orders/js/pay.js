// Moyasar form
(function () {
  const configTag = document.getElementById("moyasar-config");
  if (!configTag || typeof Moyasar === "undefined") return;

  const config = JSON.parse(configTag.textContent);
  Moyasar.init({
    element: ".mysr-form",
    language: "ar",
    amount: config.amount,
    currency: "SAR",
    description: config.description,
    publishable_api_key: config.publishable_api_key,
    callback_url: config.callback_url,
    methods: ["creditcard"],
    supported_networks: ["mada", "visa", "mastercard"],
  });
})();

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