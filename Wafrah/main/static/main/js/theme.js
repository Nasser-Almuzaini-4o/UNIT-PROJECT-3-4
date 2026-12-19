/* ==========================================================
   Wafrah — theme.js
   Sidebar, menus, messages, language toggle, icons
   ========================================================== */

(function () {
  "use strict";

  // Elements
  const shell = document.querySelector(".app-shell");
  const sidebar = document.querySelector(".sidebar");
  const sidebarToggle = document.querySelector("[data-sidebar-toggle]");
  const sidebarOpen = document.querySelector("[data-sidebar-open]");
  const backdrop = document.querySelector(".sidebar-backdrop");
  const desktopQuery = window.matchMedia("(min-width: 600px)");

  // Settings
  const ONE_YEAR = 60 * 60 * 24 * 365;


  // Cookie helper
  function setCookie(name, value) {
    document.cookie = `${name}=${value}; path=/; max-age=${ONE_YEAR}; samesite=lax`;
  }


  // Sidebar: keyboard access on mobile
  function syncSidebarInert() {
    const isClosedDrawer =
      !desktopQuery.matches && !shell.classList.contains("sidebar-mobile-open");
    sidebar.inert = isClosedDrawer;
  }

  // Sidebar: desktop expand / collapse
  function toggleExpanded() {
    const expanded = shell.classList.toggle("sidebar-expanded");
    sidebarToggle.setAttribute("aria-expanded", String(expanded));
    setCookie("sidebar", expanded ? "expanded" : "collapsed");
  }

    // Sidebar: collapse after choosing a page
  function collapseSidebar(event) {
    // Keep it open for new-tab clicks (Ctrl / Cmd / Shift / middle click)
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.button !== 0) return;
    if (!desktopQuery.matches) return;

    shell.classList.remove("sidebar-expanded");
    sidebarToggle.setAttribute("aria-expanded", "false");
    setCookie("sidebar", "collapsed");
  }
  // Sidebar: mobile drawer
  function openDrawer() {
    shell.classList.add("sidebar-mobile-open");
    sidebarOpen?.setAttribute("aria-expanded", "true");
    syncSidebarInert();
    sidebarToggle.focus();
  }

  function closeDrawer(returnFocus) {
    if (!shell.classList.contains("sidebar-mobile-open")) return;
    shell.classList.remove("sidebar-mobile-open");
    sidebarOpen?.setAttribute("aria-expanded", "false");
    syncSidebarInert();
    if (returnFocus) sidebarOpen?.focus();
  }

  // Sidebar: events
  function initSidebar() {
    if (!shell || !sidebar || !sidebarToggle) return;

    sidebarToggle.addEventListener("click", () => {
      if (desktopQuery.matches) toggleExpanded();
      else closeDrawer(true);
    });

    sidebarOpen?.addEventListener("click", openDrawer);
    backdrop?.addEventListener("click", () => closeDrawer(true));

    sidebar.querySelectorAll(".sidebar-item").forEach((item) => {
      item.addEventListener("click", (event) => {
        closeDrawer(false);
        collapseSidebar(event);
      });
    });

    desktopQuery.addEventListener("change", (event) => {
      if (event.matches) closeDrawer(false);
      syncSidebarInert();
    });
        // Collapse when clicking outside the expanded sidebar
    document.addEventListener("click", (event) => {
      if (!desktopQuery.matches || !shell.classList.contains("sidebar-expanded")) return;
      if (sidebar.contains(event.target)) return;
      toggleExpanded();
    });
    syncSidebarInert();
  }


  // Account menu: close on outside click
  function initMenus() {
    document.addEventListener("click", (event) => {
      document.querySelectorAll("details.account-menu[open]").forEach((menu) => {
        if (!menu.contains(event.target)) menu.open = false;
      });
    });
  }


  // Escape key
  function initEscape() {
    document.addEventListener("keydown", (event) => {
      if (event.key !== "Escape") return;

      closeDrawer(true);

      if (desktopQuery.matches && shell.classList.contains("sidebar-expanded")) {
        toggleExpanded();
        sidebarToggle.focus();
      }

      document.querySelectorAll("details.account-menu[open]").forEach((menu) => {
        menu.open = false;
        menu.querySelector("summary")?.focus();
      });
    });
  }


  // Messages: close buttons
  function initMessages() {
    document.querySelectorAll(".messages .msg").forEach((msg) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "msg-close";
      button.setAttribute("aria-label", "إغلاق الرسالة");
      button.innerHTML = '<i data-lucide="x"></i>';

      button.addEventListener("click", () => {
        const list = msg.parentElement;
        msg.remove();
        if (list && !list.querySelector(".msg")) list.remove();
      });

      msg.appendChild(button);
    });
  }


  // Language toggle: translation cookie
  function setTranslateCookie(value) {
    const cookie = `googtrans=${value}; path=/; max-age=${ONE_YEAR}; samesite=lax`;
    document.cookie = cookie;

    // Domain-wide copy (used by the translation engine on real domains)
    if (window.location.hostname.includes(".")) {
      document.cookie = `${cookie}; domain=.${window.location.hostname}`;
    }
  }

  // Language toggle: switch and reload
  function initLanguage() {
    const button = document.querySelector("[data-lang-toggle]");
    if (!button) return;

    button.addEventListener("click", () => {
      const target = button.dataset.lang;
      setTranslateCookie(target === "en" ? "/ar/en" : "/ar/ar");
      window.location.reload();
    });
  }


  // Icons (Lucide)
  function initIcons() {
    if (window.lucide) window.lucide.createIcons();
  }


  // Init
  initSidebar();
  initMenus();
  initEscape();
  initMessages();
  initLanguage();
  initIcons();
})();