/* ==========================================================
   Wafrah — home.js
   Countdowns, live ticker, hero deck, stat counters,
   assets rail, how-it-works tabs, reveal, card spotlight
   ========================================================== */

(function () {
  "use strict";

  const home = document.querySelector("[data-home]");
  if (!home) return;

  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = window.matchMedia("(pointer: fine)").matches;
  home.classList.add("is-ready");


  // Countdowns
  function pad(value) {
    return String(value).padStart(2, "0");
  }

  function formatRemaining(ms) {
    const total = Math.floor(ms / 1000);
    const days = Math.floor(total / 86400);
    const hours = Math.floor((total % 86400) / 3600);
    const minutes = Math.floor((total % 3600) / 60);
    const seconds = total % 60;
    if (days > 0) return `${days} يوم ${pad(hours)}:${pad(minutes)}`;
    return `${pad(hours)}:${pad(minutes)}:${pad(seconds)}`;
  }

  function initCountdowns() {
    const items = Array.from(home.querySelectorAll("[data-countdown]"))
      .map((el) => ({ el, end: Date.parse(el.getAttribute("datetime")) }))
      .filter((item) => !Number.isNaN(item.end));
    if (!items.length) return;

    function tick() {
      const now = Date.now();
      items.forEach(({ el, end }) => {
        const left = end - now;
        const prefix = el.dataset.prefix || "";
        el.textContent = left > 0 ? prefix + formatRemaining(left) : "انتهى المزاد";
        el.closest(".countdown")?.classList.toggle("is-urgent", left > 0 && left < 3600000);
      });
    }

    tick();
    setInterval(tick, 1000);
  }


  // Live ticker
  function initTicker() {
    const track = home.querySelector("[data-ticker]");
    const viewport = track?.parentElement;
    const group = track?.querySelector(".home-ticker-group");
    if (!track || !group || reduceMotion) return;

    const originals = Array.from(group.children);
    let guard = 0;
    while (group.scrollWidth < viewport.clientWidth && guard < 20) {
      originals.forEach((item) => group.appendChild(cloneHidden(item)));
      guard += 1;
    }

    track.appendChild(cloneHidden(group));
    const pixelsPerSecond = 45;
    track.style.setProperty("--ticker-duration", `${Math.max(group.scrollWidth / pixelsPerSecond, 12)}s`);
    track.classList.add("is-running");
  }

  function cloneHidden(node) {
    const clone = node.cloneNode(true);
    clone.setAttribute("aria-hidden", "true");
    clone.querySelectorAll("a").forEach((link) => link.setAttribute("tabindex", "-1"));
    if (clone.tagName === "A") clone.setAttribute("tabindex", "-1");
    return clone;
  }


  // Hero deck
  function initDeck() {
    const stage = home.querySelector("[data-stage]");
    const deck = stage?.querySelector("[data-deck]");
    const cards = deck ? Array.from(deck.querySelectorAll("[data-deck-card]")) : [];
    if (!cards.length) return;

    let order = cards.slice();
    let paused = false;

    function layout() {
      order.forEach((card, index) => {
        card.dataset.pos = index < 3 ? String(index) : "hidden";
        card.style.zIndex = String(order.length - index);
        card.tabIndex = index === 0 ? 0 : -1;
        card.setAttribute("aria-hidden", index === 0 ? "false" : "true");
      });
    }

    function next() {
      if (paused || order.length < 2) return;
      const top = order[0];
      order = order.slice(1).concat(top);
      layout();
      top.dataset.pos = "leaving";
      top.style.zIndex = String(order.length + 1);
      setTimeout(layout, 650);
    }

    layout();

    if (!reduceMotion && cards.length > 1) {
      setInterval(next, 4200);
      stage.addEventListener("mouseenter", () => { paused = true; });
      stage.addEventListener("mouseleave", () => { paused = false; });
      stage.addEventListener("focusin", () => { paused = true; });
      stage.addEventListener("focusout", () => { paused = false; });
    }

    if (!reduceMotion && finePointer) {
      stage.addEventListener("pointermove", (event) => {
        const rect = stage.getBoundingClientRect();
        const x = (event.clientX - rect.left) / rect.width - 0.5;
        const y = (event.clientY - rect.top) / rect.height - 0.5;
        deck.style.setProperty("--tilt-y", `${(x * 8).toFixed(2)}deg`);
        deck.style.setProperty("--tilt-x", `${(-y * 8).toFixed(2)}deg`);
      });
      stage.addEventListener("pointerleave", () => {
        deck.style.setProperty("--tilt-y", "0deg");
        deck.style.setProperty("--tilt-x", "0deg");
      });
    }
  }


  // Stat counters
  function animateCount(el) {
    const target = Number(el.dataset.count);
    const duration = 1200;
    const start = performance.now();

    function frame(now) {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      el.textContent = Math.round(target * eased).toLocaleString("en-US");
      if (progress < 1) requestAnimationFrame(frame);
    }

    el.textContent = "0";
    requestAnimationFrame(frame);
  }

  function initCounters() {
    const counters = Array.from(home.querySelectorAll("[data-count]"))
      .filter((el) => /^\d+$/.test(el.dataset.count || ""));
    if (!counters.length || reduceMotion || !("IntersectionObserver" in window)) return;

    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        animateCount(entry.target);
        observer.unobserve(entry.target);
      });
    }, { threshold: 0.6 });

    counters.forEach((el) => observer.observe(el));
  }


  // Assets rail
  function initRail() {
    const rail = home.querySelector("[data-rail]");
    const prev = home.querySelector("[data-rail-prev]");
    const next = home.querySelector("[data-rail-next]");
    if (!rail || !prev || !next) return;

    const isRtl = () => getComputedStyle(rail).direction === "rtl";
    const step = () => {
      const card = rail.firstElementChild;
      return card ? card.getBoundingClientRect().width + 16 : rail.clientWidth * 0.8;
    };

    function update() {
      const max = rail.scrollWidth - rail.clientWidth;
      const position = Math.abs(rail.scrollLeft);
      prev.disabled = position <= 4;
      next.disabled = position >= max - 4;
    }

    prev.addEventListener("click", () => {
      rail.scrollBy({ left: isRtl() ? step() : -step() });
    });
    next.addEventListener("click", () => {
      rail.scrollBy({ left: isRtl() ? -step() : step() });
    });

    rail.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    update();
  }


  // How-it-works tabs
  function initTabs() {
    const list = home.querySelector("[data-tabs]");
    if (!list) return;
    const tabs = Array.from(list.querySelectorAll('[role="tab"]'));

    function select(tab, focus) {
      tabs.forEach((item) => {
        const active = item === tab;
        const panel = document.getElementById(item.getAttribute("aria-controls"));
        item.setAttribute("aria-selected", String(active));
        item.tabIndex = active ? 0 : -1;
        if (!panel) return;
        panel.hidden = !active;
        if (active && !reduceMotion) {
          panel.classList.remove("is-switching");
          void panel.offsetWidth;
          panel.classList.add("is-switching");
        }
      });
      if (focus) tab.focus();
    }

    tabs.forEach((tab, index) => {
      tab.addEventListener("click", () => select(tab, false));
      tab.addEventListener("keydown", (event) => {
        const forward = isRtlElement(list) ? "ArrowLeft" : "ArrowRight";
        const backward = isRtlElement(list) ? "ArrowRight" : "ArrowLeft";
        let target = null;
        if (event.key === forward) target = tabs[(index + 1) % tabs.length];
        if (event.key === backward) target = tabs[(index - 1 + tabs.length) % tabs.length];
        if (event.key === "Home") target = tabs[0];
        if (event.key === "End") target = tabs[tabs.length - 1];
        if (!target) return;
        event.preventDefault();
        select(target, true);
      });
    });

    select(tabs.find((tab) => tab.getAttribute("aria-selected") === "true") || tabs[0], false);
  }

  function isRtlElement(el) {
    return getComputedStyle(el).direction === "rtl";
  }


  // Reveal on scroll
  function initReveal() {
    const items = home.querySelectorAll("[data-reveal]");
    if (reduceMotion || !("IntersectionObserver" in window)) {
      items.forEach((el) => el.classList.add("is-visible"));
      return;
    }

    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-visible");
        observer.unobserve(entry.target);
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });

    items.forEach((el) => observer.observe(el));
  }


  // Card spotlight
  function initSpotlight() {
    if (!finePointer || reduceMotion) return;
    home.addEventListener("pointermove", (event) => {
      const card = event.target.closest(".home-spot");
      if (!card) return;
      const rect = card.getBoundingClientRect();
      card.style.setProperty("--mx", `${event.clientX - rect.left}px`);
      card.style.setProperty("--my", `${event.clientY - rect.top}px`);
    });
  }


  // Init
  initCountdowns();
  initTicker();
  initDeck();
  initCounters();
  initRail();
  initTabs();
  initReveal();
  initSpotlight();
})();