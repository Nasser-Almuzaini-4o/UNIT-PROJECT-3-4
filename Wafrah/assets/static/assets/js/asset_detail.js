// صفحة الأصل (assets/detail.html):
// معرض الصور: الضغط على صورة صغيرة يبدّل الصورة الكبيرة في نفس الصفحة.

(() => {
  const main = document.querySelector("[data-gallery-main]");
  const thumbs = document.querySelectorAll("[data-gallery-thumb]");
  if (!main || !thumbs.length) return;

  thumbs.forEach((thumb, index) => {
    thumb.addEventListener("click", () => {
      main.src = thumb.dataset.galleryThumb;
      main.alt = main.alt.replace(/^صورة \d+/, `صورة ${index + 1}`);
      thumbs.forEach((item) => {
        item.classList.remove("is-active");
        item.setAttribute("aria-current", "false");
      });
      thumb.classList.add("is-active");
      thumb.setAttribute("aria-current", "true");
    });
  });
})();