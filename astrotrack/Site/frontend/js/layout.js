/**
 * AstroTrack — Gestion du layout partagé (`layout.js`).
 *
 * - Sidebar épurée avec lien "Validation (Chercheur)" affiché UNIQUEMENT pour les CHERCHEURS/ADMIN.
 * - Carte profil en bas à gauche cliquable qui redirige directement vers `profil.html`.
 * - Topbar avec titre, barre de recherche globale et menu déroulant de notifications (BDD + file d'attente).
 */

(function () {
  const BASE_NAV_ITEMS = [
    { key: "explorer", label: "Explorateur", href: "index.html", icon: "🧭" },
    { key: "acquisitions", label: "Mes Photos", href: "acquisitions.html", icon: "🖼️" },
    { key: "statistiques", label: "Statistiques", href: "statistiques.html", icon: "📊" },
    {
      key: "validation",
      label: "Validation",
      subLabel: "(Chercheur)",
      href: "validation.html",
      icon: "☑️",
      researcherOnly: true,
    },
  ];

  let usersCache = [];
  let currentActiveKey = "explorer";
  let notifState = {
    items: [],
    pendingCount: 0,
    dotDismissed: false,
  };

  function escapeHtml(str) {
    if (str === null || str === undefined) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatExposure(seconds) {
    const sec = Number(seconds) || 0;
    if (sec < 60) return `${sec}s`;
    const hours = Math.floor(sec / 3600);
    const mins = Math.floor((sec % 3600) / 60);
    if (hours > 0) return `${hours}h ${mins.toString().padStart(2, "0")}m`;
    return `${mins} min`;
  }

  function makeHandle(nom) {
    return (
      "@" +
      String(nom || "astro")
        .replace(/^Dr\.\s*|^Pr\.\s*/i, "")
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .replace(/[^a-zA-Z0-9]+/g, "_")
        .replace(/^_|_$/g, "")
    );
  }

  function renderStatusBadge(statut) {
    const labels = {
      BROUILLON: "Brouillon",
      SOUMISE: "Soumise",
      VALIDEE: "Validée",
      REJETEE: "Rejetée",
    };
    const safe = escapeHtml(statut);
    return `<span class="status-badge status-${safe}">${labels[statut] || safe}</span>`;
  }

  function ensureToastContainer() {
    let container = document.getElementById("toast-container");
    if (!container) {
      container = document.createElement("div");
      container.id = "toast-container";
      document.body.appendChild(container);
    }
    return container;
  }

  function showToast(message, type = "info", durationMs = 4000) {
    const container = ensureToastContainer();
    const icons = { success: "✅", error: "⛔", warning: "⚠️", info: "ℹ️" };
    const el = document.createElement("div");
    el.className = `toast ${type}`;
    el.innerHTML = `<span>${icons[type] || "ℹ️"}</span><span>${escapeHtml(message)}</span>`;
    container.appendChild(el);
    setTimeout(() => {
      el.style.opacity = "0";
      el.style.transition = "opacity 0.25s ease";
      setTimeout(() => el.remove(), 260);
    }, durationMs);
  }

  function showAlertBanner(message, type = "error") {
    const banner = document.getElementById("alert-banner");
    if (!banner) return;
    const textEl = banner.querySelector(".alert-message");
    banner.className = `alert-banner visible ${type}`;
    if (textEl) textEl.textContent = message;
    banner.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function clearAlertBanner() {
    const banner = document.getElementById("alert-banner");
    if (!banner) return;
    banner.className = "alert-banner";
  }

  function getDismissedNotifIds(userId) {
    try {
      const raw = localStorage.getItem(`astrotrack_dismissed_notifs_${userId}`);
      return raw ? new Set(JSON.parse(raw)) : new Set();
    } catch (_err) {
      return new Set();
    }
  }

  function saveDismissedNotifIds(userId, idSet) {
    try {
      localStorage.setItem(
        `astrotrack_dismissed_notifs_${userId}`,
        JSON.stringify([...idSet])
      );
    } catch (_err) {
      // ignore storage errors
    }
  }

  function getSeenPendingKey(userId) {
    return `astrotrack_seen_pending_${userId}`;
  }

  function renderSidebarNav(activeUser) {
    const nav = document.getElementById("sidebar-nav");
    if (!nav) return;
    const canValidate =
      activeUser && (activeUser.role === "CHERCHEUR" || activeUser.role === "ADMIN");

    nav.innerHTML = BASE_NAV_ITEMS.filter(
      (item) => !item.researcherOnly || canValidate
    )
      .map(
        (item) => `
        <a class="nav-link ${item.key === currentActiveKey ? "active" : ""}" href="${item.href}">
          <span class="nav-icon">${item.icon}</span>
          <span class="nav-label">
            ${item.label}
            ${item.subLabel ? `<span class="nav-link-sub">${item.subLabel}</span>` : ""}
          </span>
        </a>`
      )
      .join("");
  }

  function renderProfileFooter(activeUser, reputationScore) {
    const trigger = document.getElementById("profile-card-trigger");
    if (!trigger) return;

    const roleLabel =
      activeUser.role === "ADMIN"
        ? "Administrateur"
        : activeUser.role === "CHERCHEUR"
          ? "Chercheur Scientifique"
          : "Astronome Amateur";
    const initiales =
      activeUser.avatar_initiales ||
      activeUser.nom
        .split(" ")
        .map((p) => p[0])
        .join("")
        .slice(0, 2)
        .toUpperCase();
    const score = reputationScore ?? activeUser.score_reputation ?? 0;
    const pct = Math.min(100, Math.round((score / 600) * 100));

    trigger.innerHTML = `
      <div class="avatar-circle">${escapeHtml(initiales)}</div>
      <div class="profile-mini-info">
        <div class="profile-mini-role">${roleLabel}</div>
        <div class="profile-mini-name">${escapeHtml(activeUser.nom)}</div>
        <div class="profile-mini-bar">
          <div class="profile-mini-bar-fill" style="width:${Math.max(12, pct)}%;"></div>
        </div>
        <div class="profile-mini-score">Score : ${score} pts</div>
      </div>
    `;
  }

  function updateNotifDot() {
    const dot = document.getElementById("notif-dot");
    if (!dot) return;
    const user = window.AstroAPI.getActiveUser();
    const dismissed = getDismissedNotifIds(user.id);
    const hasUnread = notifState.items.some(
      (n) => !n.est_lue && !dismissed.has(n.id_notification)
    );
    const seenPending = Number(localStorage.getItem(getSeenPendingKey(user.id)) || -1);
    const hasUnseenPending =
      notifState.pendingCount > 0 && seenPending !== notifState.pendingCount;

    const show = !notifState.dotDismissed && (hasUnread || hasUnseenPending);
    dot.style.display = show ? "block" : "none";
  }

  function renderNotifDropdown() {
    const dropdown = document.getElementById("notif-dropdown");
    if (!dropdown) return;

    const user = window.AstroAPI.getActiveUser();
    const dismissed = getDismissedNotifIds(user.id);
    const visibleItems = notifState.items.filter((n) => !dismissed.has(n.id_notification));
    const hasUnread = visibleItems.some((n) => !n.est_lue);
    const isReviewer = user.role === "CHERCHEUR" || user.role === "ADMIN";
    const hidePending =
      sessionStorage.getItem(`astrotrack_hide_pending_${user.id}`) === "1";

    const pendingBanner =
      isReviewer && notifState.pendingCount > 0 && !hidePending
        ? `
        <div class="notif-pending-banner">
          <a href="validation.html" class="notif-pending-link">
            <span>⏳ <strong>${notifState.pendingCount}</strong> demande${notifState.pendingCount > 1 ? "s" : ""} en attente d'évaluation</span>
            <span>→</span>
          </a>
          <button type="button" class="notif-icon-action" id="notif-dismiss-pending" title="Masquer">✕</button>
        </div>`
        : "";

    const listHtml = visibleItems.length
      ? visibleItems
          .map(
            (n) => `
          <div class="notif-item ${n.est_lue ? "read" : "unread"}" data-notif-id="${n.id_notification}">
            <div class="notif-item-body">
              <div class="notif-item-msg">${escapeHtml(n.message)}</div>
              <div class="notif-item-date mono">${escapeHtml(n.date_creation)}</div>
            </div>
            <div class="notif-item-actions">
              ${
                !n.est_lue
                  ? `<button type="button" class="notif-icon-action btn-notif-read" data-id="${n.id_notification}" title="Marquer comme lue">✓</button>`
                  : ""
              }
              <button type="button" class="notif-icon-action btn-notif-del" data-id="${n.id_notification}" title="Supprimer">✕</button>
            </div>
          </div>`
          )
          .join("")
      : `<div class="notif-empty">Aucune notification récente.</div>`;

    dropdown.innerHTML = `
      <div class="notif-dropdown-head">
        <span>Notifications</span>
        ${
          hasUnread
            ? `<button type="button" id="notif-mark-all-btn" class="notif-text-btn">Tout marquer lu</button>`
            : ""
        }
      </div>
      ${pendingBanner}
      <div class="notif-dropdown-list">${listHtml}</div>
    `;

    dropdown.querySelector("#notif-dismiss-pending")?.addEventListener("click", (e) => {
      e.stopPropagation();
      sessionStorage.setItem(`astrotrack_hide_pending_${user.id}`, "1");
      renderNotifDropdown();
    });

    dropdown.querySelector("#notif-mark-all-btn")?.addEventListener("click", async (e) => {
      e.stopPropagation();
      try {
        await window.AstroAPI.markAllNotificationsRead();
        notifState.items = notifState.items.map((n) => ({ ...n, est_lue: true }));
        updateNotifDot();
        renderNotifDropdown();
      } catch (err) {
        showToast(err.detail || err.message, "error");
      }
    });

    dropdown.querySelectorAll(".btn-notif-read").forEach((btn) => {
      btn.addEventListener("click", async (e) => {
        e.stopPropagation();
        const id = Number(btn.dataset.id);
        try {
          await window.AstroAPI.markNotificationRead(id);
          notifState.items = notifState.items.map((n) =>
            n.id_notification === id ? { ...n, est_lue: true } : n
          );
          updateNotifDot();
          renderNotifDropdown();
        } catch (err) {
          showToast(err.detail || err.message, "error");
        }
      });
    });

    dropdown.querySelectorAll(".btn-notif-del").forEach((btn) => {
      btn.addEventListener("click", async (e) => {
        e.stopPropagation();
        const id = Number(btn.dataset.id);
        const item = notifState.items.find((n) => n.id_notification === id);
        if (item && !item.est_lue) {
          try {
            await window.AstroAPI.markNotificationRead(id);
            item.est_lue = true;
          } catch (_err) {
            // keep local dismissal even if network fails
          }
        }
        const updatedDismissed = getDismissedNotifIds(user.id);
        updatedDismissed.add(id);
        saveDismissedNotifIds(user.id, updatedDismissed);
        updateNotifDot();
        renderNotifDropdown();
      });
    });
  }

  async function loadNotifications() {
    const user = window.AstroAPI.getActiveUser();
    const isReviewer = user.role === "CHERCHEUR" || user.role === "ADMIN";
    notifState.dotDismissed = false;

    try {
      const [notifs, pending] = await Promise.all([
        window.AstroAPI.getNotifications(),
        isReviewer ? window.AstroAPI.getObservations({ statut: "SOUMISE" }) : Promise.resolve([]),
      ]);
      notifState.items = Array.isArray(notifs) ? notifs : [];
      notifState.pendingCount = Array.isArray(pending) ? pending.length : 0;
    } catch (_err) {
      notifState.items = [];
      notifState.pendingCount = 0;
    }

    updateNotifDot();
    renderNotifDropdown();
  }

  async function refreshUserVisuals(user) {
    try {
      const prof = await window.AstroAPI.getProfil(user.id);
      const enriched = { ...user, ...prof.utilisateur };
      renderProfileFooter(enriched, prof.utilisateur.score_reputation);
    } catch (_err) {
      renderProfileFooter(user, user.score_reputation || 0);
    }
  }

  async function loadUsersAndSync() {
    const current = window.AstroAPI.getActiveUser();
    try {
      usersCache = await window.AstroAPI.getUsers();
      const matched = usersCache.find((u) => u.id === current.id) || usersCache[0];
      if (matched) {
        window.AstroAPI.setActiveUser(matched);
        renderSidebarNav(matched);
        await Promise.all([refreshUserVisuals(matched), loadNotifications()]);
      }
    } catch (err) {
      showToast(`Impossible de charger les profils : ${err.message}`, "error");
    }
  }

  async function init(activeKey, title, _subtitle) {
    currentActiveKey = activeKey;
    const pageRoot = document.getElementById("page-root");
    const initialContent = pageRoot ? pageRoot.innerHTML : "";
    const activeUser = window.AstroAPI.getActiveUser();

    document.body.innerHTML = `
      <div class="app-shell">
        <aside class="sidebar">
          <a href="index.html" class="sidebar-brand">
            <div class="brand-icon">🔭</div>
            <div class="brand-title">Astro<span>Track</span></div>
          </a>

          <nav id="sidebar-nav" class="sidebar-nav"></nav>

          <div class="sidebar-footer">
            <a href="profil.html" id="profile-card-trigger" class="profile-card-trigger" title="Voir mon profil"></a>
          </div>
        </aside>

        <div class="main-wrapper">
          <header class="topbar">
            <h1 class="topbar-title">${escapeHtml(title)}</h1>

            <div class="topbar-search">
              <span class="topbar-search-icon">🔍</span>
              <input id="global-search-input" type="search" placeholder="Rechercher (M31, Orion, auteur...)" aria-label="Rechercher une observation">
            </div>

            <div class="topbar-actions">
              <div class="notif-wrapper">
                <button id="notif-bell-btn" class="icon-btn" type="button" title="Notifications" aria-expanded="false">
                  🔔<span id="notif-dot" class="notif-dot" style="display:none;"></span>
                </button>
                <div id="notif-dropdown" class="notif-dropdown" role="menu"></div>
              </div>
            </div>
          </header>

          <div id="alert-banner" class="alert-banner" role="alert">
            <span class="alert-message"></span>
            <button class="alert-close" type="button" aria-label="Fermer l'alerte">&times;</button>
          </div>

          <main id="page-root" class="content-area">
            ${initialContent}
          </main>
        </div>
      </div>
      <div id="toast-container"></div>
    `;

    renderSidebarNav(activeUser);
    renderProfileFooter(activeUser);

    document.querySelector("#alert-banner .alert-close")?.addEventListener("click", clearAlertBanner);

    const bellBtn = document.getElementById("notif-bell-btn");
    const notifDropdown = document.getElementById("notif-dropdown");

    bellBtn?.addEventListener("click", async (e) => {
      e.stopPropagation();
      const willOpen = !notifDropdown?.classList.contains("open");
      notifDropdown?.classList.toggle("open", willOpen);
      bellBtn.setAttribute("aria-expanded", String(willOpen));

      if (willOpen) {
        const user = window.AstroAPI.getActiveUser();
        notifState.dotDismissed = true;
        localStorage.setItem(getSeenPendingKey(user.id), String(notifState.pendingCount));
        updateNotifDot();
        await loadNotifications();
        notifState.dotDismissed = true;
        updateNotifDot();
      }
    });

    document.addEventListener("click", (e) => {
      if (notifDropdown && !notifDropdown.contains(e.target) && !bellBtn?.contains(e.target)) {
        notifDropdown.classList.remove("open");
        bellBtn?.setAttribute("aria-expanded", "false");
      }
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && notifDropdown?.classList.contains("open")) {
        notifDropdown.classList.remove("open");
        bellBtn?.setAttribute("aria-expanded", "false");
      }
    });

    window.addEventListener("astro:user-changed", async (e) => {
      const updated = e.detail || window.AstroAPI.getActiveUser();
      renderSidebarNav(updated);
      await Promise.all([refreshUserVisuals(updated), loadNotifications()]);
    });

    // Recherche globale : filtre sur l'explorateur ou redirige vers l'explorateur avec ?q=
    const searchInput = document.getElementById("global-search-input");
    if (searchInput) {
      const params = new URLSearchParams(window.location.search);
      if (params.get("q")) searchInput.value = params.get("q");

      searchInput.addEventListener("input", () => {
        window.dispatchEvent(
          new CustomEvent("astro:global-search", { detail: searchInput.value })
        );
      });
      searchInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && currentActiveKey !== "explorer") {
          window.location.href = `index.html?q=${encodeURIComponent(searchInput.value.trim())}`;
        }
      });
    }

    await loadUsersAndSync();
  }

  window.AstroLayout = {
    init,
    escapeHtml,
    formatExposure,
    makeHandle,
    renderStatusBadge,
    showToast,
    showAlertBanner,
    clearAlertBanner,
  };
})();
