// المفضلة: زر القلب يشتغل بدون إعادة تحميل الصفحة.
// بدون JavaScript يشتغل الزر كنموذج عادي ويرجع لنفس الصفحة.
(() => {
  const setState = (form, active) => {
    const button = form.querySelector("button");
    const text = active ? "إزالة من المفضلة" : "إضافة إلى المفضلة";
    button.classList.toggle("is-active", active);
    button.setAttribute("aria-pressed", String(active));
    button.setAttribute("aria-label", text);
    button.title = text;
    const label = button.querySelector("[data-favorite-text]");
    if (label) label.textContent = active ? "في المفضلة" : "أضف للمفضلة";
  };

  const updateCount = (count) => {
    document.querySelectorAll("[data-favorites-count]").forEach((badge) => {
      badge.textContent = count;
      badge.hidden = count === 0;
    });
  };

  document.addEventListener("submit", async (event) => {
    const form = event.target.closest("[data-favorite-form]");
    if (!form) return;
    event.preventDefault();

    const button = form.querySelector("button");
    if (button.disabled) return;
    button.disabled = true;

    try {
      const response = await fetch(form.action, {
        method: "POST",
        body: new FormData(form),
        headers: { Accept: "application/json" },
      });
      const data = await response.json();
      if (!data.ok) {
        alertBox(data.error);
        return;
      }
      // كل أزرار نفس الأصل في الصفحة (البطاقة وصفحة الأصل)
      document
        .querySelectorAll(`[data-favorite-form][data-asset="${data.asset}"]`)
        .forEach((item) => setState(item, data.is_favorite));
      updateCount(data.count);

      // في صفحة المفضلة: الإزالة تشيل البطاقة
      if (!data.is_favorite && document.querySelector("[data-favorites-page]")) {
        form.closest("[data-favorite-card]")?.remove();
        if (!document.querySelector("[data-favorites-page] [data-favorite-card]")) {
          window.location.reload();
        }
      }
    } catch (error) {
      form.submit(); // لو فشل الاتصال: نرسل النموذج العادي
    } finally {
      button.disabled = false;
    }
  });

  // رسالة خطأ بسيطة بدون نوافذ المتصفح
  function alertBox(message) {
    let box = document.querySelector("[data-favorite-alert]");
    if (!box) {
      box = document.createElement("p");
      box.className = "msg msg-error favorite-alert";
      box.setAttribute("role", "alert");
      box.dataset.favoriteAlert = "";
      document.body.append(box);
    }
    box.textContent = message;
    box.hidden = false;
    clearTimeout(box._timer);
    box._timer = setTimeout(() => { box.hidden = true; }, 4000);
  }
})();