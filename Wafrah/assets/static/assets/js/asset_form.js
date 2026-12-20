// صفحة إضافة وتعديل الأصل (assets/form.html):



// إظهار حقلي مسؤول الاستلام حسب التشيك بوكس
(() => {
  const toggle = document.querySelector("#id_has_pickup_contact");
  const fields = document.querySelector("[data-pickup-contact]");
  if (!toggle || !fields) return;
  const update = () => { fields.hidden = !toggle.checked; };
  toggle.addEventListener("change", update);
  update();
})();

// اختيار صور متعددة: تتجمع الصور مع كل اختيار أو سحب، مع معاينة وزر إزالة لكل صورة
(() => {
  const picker = document.querySelector("[data-image-picker]");
  const input = picker?.querySelector('input[type="file"]');
  if (!input) return;
  try { new DataTransfer(); } catch { return; }  // متصفح قديم: يبقى الحقل العادي

  const zone = picker.querySelector("[data-drop-zone]");
  const previews = picker.querySelector("[data-previews]");
  const countBox = picker.querySelector("[data-picker-count]");
  const errorBox = picker.querySelector("[data-picker-error]");
  const TYPES = ["image/jpeg", "image/png", "image/webp"];
  const MAX_SIZE = 5 * 1024 * 1024;
  const key = (file) => `${file.name}|${file.size}|${file.lastModified}`;
  let files = [];

  picker.classList.add("is-enhanced");

  const render = () => {
    previews.querySelectorAll("img").forEach((img) => URL.revokeObjectURL(img.src));
    previews.textContent = "";
    files.forEach((file, index) => {
      const tile = document.createElement("div");
      tile.className = "preview-tile";
      const img = document.createElement("img");
      img.src = URL.createObjectURL(file);
      img.alt = file.name;
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "preview-remove";
      remove.setAttribute("aria-label", `إزالة ${file.name}`);
      remove.textContent = "×";
      remove.addEventListener("click", () => {
        files.splice(index, 1);
        sync();
      });
      tile.append(img, remove);
      previews.append(tile);
    });
    countBox.hidden = files.length === 0;
    countBox.textContent = `${files.length} ${files.length === 1 ? "صورة جاهزة" : "صور جاهزة"} للرفع عند الحفظ`;
  };

  const sync = () => {
    const transfer = new DataTransfer();
    files.forEach((file) => transfer.items.add(file));
    input.files = transfer.files;
    render();
  };

  const add = (list) => {
    const rejected = [];
    Array.from(list).forEach((file) => {
      if (!TYPES.includes(file.type) || file.size > MAX_SIZE) {
        rejected.push(file.name);
      } else if (!files.some((existing) => key(existing) === key(file))) {
        files.push(file);
      }
    });
    errorBox.hidden = rejected.length === 0;
    errorBox.textContent = rejected.length
      ? `لم تُضف: ${rejected.join("، ")}. المسموح JPG أو PNG أو WebP حتى 5 ميجابايت.`
      : "";
    sync();
  };

  input.addEventListener("change", () => add(input.files));

  ["dragenter", "dragover"].forEach((type) => zone.addEventListener(type, (event) => {
    event.preventDefault();
    zone.classList.add("is-dragover");
  }));
  ["dragleave", "drop"].forEach((type) => zone.addEventListener(type, () => {
    zone.classList.remove("is-dragover");
  }));
  zone.addEventListener("drop", (event) => {
    event.preventDefault();
    add(event.dataTransfer.files);
  });
})();

// اقتراح الحالة والإهلاك: يرسل الصور المختارة (أو المحفوظة) ويعبّي الحقلين بدون حفظ
(() => {
  const form = document.querySelector("[data-asset-form]");
  const button = form?.querySelector("[data-ai-suggest]");
  const box = form?.querySelector("[data-ai-result]");
  if (!button) return;

  const show = (text, kind) => {
    box.textContent = "";
    box.className = `form-group-full ai-result msg msg-${kind}`;
    const strong = document.createElement("strong");
    strong.textContent = kind === "error" ? "خطأ: " : "اقتراح: ";
    box.append(strong, text);
    box.hidden = false;
  };

  button.addEventListener("click", async () => {
    const data = new FormData();
    data.append("csrfmiddlewaretoken", form.elements.csrfmiddlewaretoken.value);
    ["title", "category", "description"].forEach((name) => {
      if (form.elements[name]) data.append(name, form.elements[name].value);
    });
    if (button.dataset.asset) data.append("asset", button.dataset.asset);
    Array.from(form.elements.images?.files || []).forEach((file) => data.append("images", file));

    button.classList.add("is-loading");
    button.setAttribute("aria-busy", "true");
    try {
      const response = await fetch(button.dataset.url, { method: "POST", body: data });
      const result = await response.json().catch(() => ({ ok: false, error: "تعذر تحليل الصور الآن، حاول لاحقاً." }));
      if (!result.ok) {
        show(result.error, "error");
        return;
      }
      form.elements.condition.value = result.condition;
      form.elements.depreciation_percent.value = result.depreciation_percent;
      show(
        `الحالة «${result.condition_label}» وإهلاك ${result.depreciation_percent}%. ${result.reasons} ` +
        "عبّينا الحقلين، وتقدر تعدّلها أو تطلب اقتراحاً آخر. ما يُحفظ شيء قبل ما تضغط حفظ.",
        "info"
      );
    } catch (error) {
      show("تعذر الاتصال بالخادم، تأكد من الإنترنت وحاول مرة أخرى.", "error");
    } finally {
      button.classList.remove("is-loading");
      button.removeAttribute("aria-busy");
    }
  });
})();