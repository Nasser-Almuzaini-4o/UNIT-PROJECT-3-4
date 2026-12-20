//(accounts/profile_edit.html):

(() => {
  const editor = document.querySelector("[data-avatar-editor]");
  const input = editor?.querySelector('input[type="file"]');
  if (!input) return;

  const preview = editor.querySelector("[data-avatar-preview]");
  const remove = editor.querySelector('input[name="remove_photo"]');
  const help = editor.querySelector("[data-avatar-help]");
  const original = preview.innerHTML;
  const helpText = help?.textContent || "";
  const TYPES = ["image/jpeg", "image/png", "image/webp"];
  const MAX_SIZE = 5 * 1024 * 1024;
  let objectUrl = null;

  const showImage = (src) => {
    preview.textContent = "";
    const circle = document.createElement("span");
    circle.className = "avatar avatar-lg has-image";
    const img = document.createElement("img");
    img.src = src;
    img.alt = "";
    circle.append(img);
    preview.append(circle);
  };

  const reset = () => {
    if (objectUrl) URL.revokeObjectURL(objectUrl);
    objectUrl = null;
    preview.innerHTML = original;
  };

  input.addEventListener("change", () => {
    const file = input.files[0];
    if (help) help.textContent = helpText;
    if (!file) {
      reset();
      return;
    }
    if (!TYPES.includes(file.type) || file.size > MAX_SIZE) {
      input.value = "";
      reset();
      if (help) help.textContent = "الصورة لازم تكون JPG أو PNG أو WebP وحجمها حتى 5 ميجابايت.";
      return;
    }
    if (objectUrl) URL.revokeObjectURL(objectUrl);
    objectUrl = URL.createObjectURL(file);
    showImage(objectUrl);
    if (remove) remove.checked = false;
  });

  remove?.addEventListener("change", () => {
    if (remove.checked) {
      input.value = "";
      reset();
      preview.classList.add("is-removing");
    } else {
      preview.classList.remove("is-removing");
    }
  });
})();