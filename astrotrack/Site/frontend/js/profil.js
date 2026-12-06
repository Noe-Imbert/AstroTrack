/**
 * AstroTrack — Logique de `profil.html` (Profil & Grille photo style Instagram).
 */

(function () {
  const { escapeHtml, formatExposure, makeHandle, renderStatusBadge, showToast } = window.AstroLayout;

  let activeTab = "posts";
  let profileData = null;
  let allUserObs = [];

  function renderGrid(items, emptyMessage) {
    if (!items.length) {
      return `<div class="empty-state">${escapeHtml(emptyMessage)}</div>`;
    }

    return `
      <div class="ig-grid">
        ${items
          .map(
            (obs) => `
            <article class="ig-tile" data-obs-id="${obs.id}">
              <img src="${escapeHtml(window.AstroAPI.resolveMediaUrl(obs.image_url))}" alt="${escapeHtml(obs.titre)}" loading="lazy">
              <div class="ig-tile-badge">
                <span class="object-tag">${escapeHtml(obs.corps_celeste_designation)}</span>
                ${renderStatusBadge(obs.statut)}
              </div>
              <div class="ig-tile-overlay">
                <div class="ig-tile-title">${escapeHtml(obs.titre)}</div>
                <div class="ig-tile-metrics">
                  <span>★ ${obs.note_moyenne !== null ? `${obs.note_moyenne}/100` : "—"}</span>
                  <span>⏱ ${formatExposure(obs.temps_exposition_sec)}</span>
                  <span>Bortle ${obs.indice_bortle}</span>
                </div>
              </div>
            </article>`
          )
          .join("")}
      </div>`;
  }

  function renderEvalsTab(evals) {
    if (!evals.length) {
      return `<div class="empty-state">Aucune évaluation scientifique rédigée par ce compte.</div>`;
    }
    return `
      <div class="two-col">
        ${evals
          .map(
            (ev) => `
            <article class="panel">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                <strong>Observation #${ev.observation_id}</strong>
                <span class="mono" style="color:var(--accent-cyan); font-weight:700;">${ev.note}/100</span>
              </div>
              <p style="color:var(--text-secondary); font-size:13.5px; margin-bottom:8px;">${escapeHtml(ev.commentaire)}</p>
              <div class="mono" style="font-size:11.5px; color:var(--text-muted);">${escapeHtml(ev.date_evaluation)}</div>
            </article>`
          )
          .join("")}
      </div>`;
  }

  function renderActiveTab() {
    const container = document.getElementById("profil-tab-content");
    if (!container || !profileData) return;

    if (activeTab === "posts") {
      const published = allUserObs.filter((o) => o.statut !== "BROUILLON");
      container.innerHTML = renderGrid(
        published,
        "Aucune publication pour le moment. Soumettez votre première photo depuis Mes Photos !"
      );
    } else if (activeTab === "drafts") {
      const drafts = allUserObs.filter((o) => o.statut === "BROUILLON");
      container.innerHTML = renderGrid(
        drafts,
        "Aucun brouillon privé en cours (RLS)."
      );
    } else {
      container.innerHTML = renderEvalsTab(profileData.dernieres_evaluations || []);
    }

    container.querySelectorAll(".ig-tile").forEach((tile) => {
      tile.addEventListener("click", () => openLightbox(Number(tile.dataset.obsId)));
    });
  }

  async function openLightbox(obsId) {
    const modal = document.getElementById("profil-modal");
    const titleEl = document.getElementById("profil-modal-title");
    const bodyEl = document.getElementById("profil-modal-body");
    if (!modal || !bodyEl) return;

    try {
      const [obs, evals] = await Promise.all([
        window.AstroAPI.getObservation(obsId),
        window.AstroAPI.getEvaluations(obsId),
      ]);

      titleEl.textContent = obs.titre.startsWith(obs.corps_celeste_designation)
        ? obs.titre
        : `${obs.corps_celeste_designation} — ${obs.titre}`;

      const evalHtml = evals.length
        ? evals
            .map(
              (ev) => `
              <div class="panel" style="padding:12px; margin-bottom:10px; background:var(--bg-input);">
                <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
                  <strong>${escapeHtml(ev.evaluateur_nom)}</strong>
                  <span class="mono" style="color:var(--accent-cyan); font-weight:600;">${ev.note}/100</span>
                </div>
                <p style="color:var(--text-secondary); font-size:13px;">${escapeHtml(ev.commentaire)}</p>
              </div>`
            )
            .join("")
        : `<p style="color:var(--text-muted); font-size:13px;">Aucune évaluation enregistrée.</p>`;

      bodyEl.innerHTML = `
        <img src="${escapeHtml(window.AstroAPI.resolveMediaUrl(obs.image_url))}" alt="${escapeHtml(obs.titre)}" style="width:100%; max-height:340px; object-fit:cover; border-radius:12px; margin-bottom:14px;">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
          <span class="mono" style="font-size:12px; color:var(--text-secondary);">Acquise le ${escapeHtml(obs.date_acquisition)} · ${escapeHtml(obs.corps_celeste_nom)}</span>
          ${renderStatusBadge(obs.statut)}
        </div>
        <div class="obs-meta" style="margin-bottom:14px;">
          <span>RA : ${escapeHtml(obs.ra)}</span>
          <span>DEC : ${escapeHtml(obs.dec)}</span>
          <span>Exposition : ${formatExposure(obs.temps_exposition_sec)}</span>
          <span>Bortle : ${obs.indice_bortle}/9</span>
          <span style="grid-column: 1 / -1;">Optique : ${escapeHtml(obs.materiel_optique)}</span>
        </div>
        <p style="color:var(--text-secondary); margin-bottom:16px;">${escapeHtml(obs.notes_techniques || "Aucune note technique.")}</p>
        ${
          obs.statut === "BROUILLON"
            ? `<div style="margin-bottom:16px;"><a href="acquisitions.html" class="btn btn-primary btn-sm">Gérer / Soumettre ce brouillon →</a></div>`
            : ""
        }
        <h3 class="panel-title" style="margin-bottom:10px;">Évaluations (${evals.length})</h3>
        ${evalHtml}
      `;
      modal.classList.add("open");
      modal.setAttribute("aria-hidden", "false");
    } catch (err) {
      showToast(err.detail || err.message, "error");
    }
  }

  async function loadProfile() {
    const active = window.AstroAPI.getActiveUser();
    try {
      const [prof, userObs, usersList] = await Promise.all([
        window.AstroAPI.getProfil(active.id),
        window.AstroAPI.getObservations({ auteur_id: active.id }),
        window.AstroAPI.getUsers(),
      ]);
      profileData = prof;
      allUserObs = userObs;

      const { utilisateur: u, rang, compteurs } = prof;
      const publishedCount = userObs.filter((o) => o.statut !== "BROUILLON").length;
      const roleText =
        u.role === "ADMIN"
          ? "Administrateur"
          : u.role === "CHERCHEUR"
            ? "Chercheur Scientifique"
            : "Astronome Amateur";

      const accountOptions = (usersList || [])
        .map(
          (usr) =>
            `<option value="${usr.id}" ${usr.id === u.id ? "selected" : ""}>${escapeHtml(usr.nom)} (${escapeHtml(usr.role)})</option>`
        )
        .join("");

      document.getElementById("profil-hero").innerHTML = `
        <div class="ig-avatar-ring">
          <div class="ig-avatar-inner">${escapeHtml(u.avatar_initiales)}</div>
        </div>

        <div class="ig-info">
          <div class="ig-top-row">
            <h2 class="ig-username">${escapeHtml(makeHandle(u.nom))}</h2>
            <span class="role-chip ${u.role.toLowerCase()}">${roleText}</span>
            <span class="mono" style="font-size:12px; color:var(--accent-emerald);">✦ ${escapeHtml(rang)}</span>
            <div class="profil-switcher-wrap">
              <label for="profil-account-switch" class="profil-switcher-label">Compte (RLS)</label>
              <select id="profil-account-switch" class="select" aria-label="Changer de compte rapidement">
                ${accountOptions}
              </select>
              ${
                u.role === "AMATEUR"
                  ? `<a href="acquisitions.html" class="btn btn-primary btn-sm">+ Nouvelle photo</a>`
                  : ""
              }
            </div>
          </div>

          <div class="ig-stats-row">
            <div><strong>${publishedCount}</strong> <span>publications</span></div>
            <div><strong>${compteurs.validees}</strong> <span>validées</span></div>
            <div><strong>${u.score_reputation}</strong> <span>pts réputation</span></div>
            <div><strong>${compteurs.evaluations_donnees}</strong> <span>évaluations</span></div>
          </div>

          <div class="ig-bio">
            <strong style="color:var(--text-primary);">${escapeHtml(u.nom)}</strong> · ${escapeHtml(u.affiliation)}<br>
            <span>${escapeHtml(u.specialite)}</span>
          </div>
        </div>
      `;

      document.getElementById("profil-account-switch")?.addEventListener("change", (e) => {
        const chosen = (usersList || []).find((usr) => usr.id === Number(e.target.value));
        if (!chosen) return;
        window.AstroAPI.setActiveUser(chosen);
        showToast(`Compte actif : ${chosen.nom} (${chosen.role})`, "info");
        window.dispatchEvent(new CustomEvent("astro:user-changed", { detail: chosen }));
      });

      renderActiveTab();
    } catch (err) {
      showToast(err.detail || err.message, "error");
    }
  }

  document.addEventListener("DOMContentLoaded", async () => {
    await window.AstroLayout.init("profil", "Mon Profil");

    document.querySelectorAll("#profil-tabs .ig-tab").forEach((tab) => {
      tab.addEventListener("click", () => {
        document.querySelectorAll("#profil-tabs .ig-tab").forEach((t) => t.classList.remove("active"));
        tab.classList.add("active");
        activeTab = tab.dataset.tab;
        renderActiveTab();
      });
    });

    const modal = document.getElementById("profil-modal");
    const closeModal = () => {
      modal?.classList.remove("open");
      modal?.setAttribute("aria-hidden", "true");
    };
    document.getElementById("profil-modal-close")?.addEventListener("click", closeModal);
    modal?.addEventListener("click", (e) => {
      if (e.target === modal) closeModal();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && modal?.classList.contains("open")) closeModal();
    });

    window.addEventListener("astro:user-changed", loadProfile);
    await loadProfile();
  });
})();
