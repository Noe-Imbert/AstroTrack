/**
 * AstroTrack — Logique de `index.html` (Galerie photo explorateur — observations VALIDEE uniquement).
 */

(function () {
  const { escapeHtml, formatExposure, makeHandle, showToast } = window.AstroLayout;

  let corpsTypeMap = {};
  let activeCategory = "";
  let searchQuery = "";
  let sortMode = "date_desc";

  async function loadCatalogueMap() {
    const corps = await window.AstroAPI.getCorpsCelestes();
    corpsTypeMap = {};
    corps.forEach((c) => {
      corpsTypeMap[c.id] = c.type_objet;
    });
  }

  function sortObservations(list) {
    const copy = [...list];
    if (sortMode === "score_desc") {
      return copy.sort((a, b) => (b.note_moyenne ?? -1) - (a.note_moyenne ?? -1));
    }
    if (sortMode === "expo_desc") {
      return copy.sort((a, b) => b.temps_exposition_sec - a.temps_exposition_sec);
    }
    if (sortMode === "bortle_asc") {
      return copy.sort((a, b) => a.indice_bortle - b.indice_bortle);
    }
    return copy.sort((a, b) => b.date_acquisition.localeCompare(a.date_acquisition));
  }

  async function loadObservations() {
    const grid = document.getElementById("gallery-grid");
    if (!grid) return;

    try {
      let observations = await window.AstroAPI.getObservations({
        statut: "VALIDEE",
        search: searchQuery,
      });

      observations = observations.filter((obs) => obs.statut === "VALIDEE");

      if (activeCategory) {
        observations = observations.filter(
          (obs) => corpsTypeMap[obs.corps_celeste_id] === activeCategory
        );
      }

      observations = sortObservations(observations);

      if (!observations.length) {
        grid.innerHTML = `
          <div class="empty-state">
            Aucune observation validée ne correspond à cette catégorie ou recherche.
          </div>`;
        return;
      }

      grid.innerHTML = observations
        .map((obs) => {
          const scoreBadge =
            obs.note_moyenne !== null && obs.note_moyenne !== undefined
              ? `<span class="gallery-score mono">★ ${obs.note_moyenne}/100</span>`
              : "";

          return `
            <article class="gallery-card btn-detail" data-id="${obs.id}" tabindex="0" role="button" aria-label="${escapeHtml(obs.titre)}">
              <img src="${escapeHtml(window.AstroAPI.resolveMediaUrl(obs.image_url))}" alt="${escapeHtml(obs.titre)}" loading="lazy">
              <div class="gallery-card-overlay">
                <div class="gallery-card-top">
                  <span class="object-tag">${escapeHtml(obs.corps_celeste_designation)}</span>
                  ${scoreBadge}
                </div>
                <div class="gallery-card-caption">
                  <div class="gallery-card-title">${escapeHtml(obs.corps_celeste_nom)} — ${escapeHtml(obs.titre)}</div>
                  <div class="gallery-card-author">${escapeHtml(makeHandle(obs.auteur_nom))}</div>
                </div>
              </div>
            </article>`;
        })
        .join("");

      grid.querySelectorAll(".btn-detail").forEach((el) => {
        el.addEventListener("click", () => openDetailModal(Number(el.dataset.id)));
        el.addEventListener("keydown", (e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            openDetailModal(Number(el.dataset.id));
          }
        });
      });
    } catch (err) {
      showToast(err.detail || err.message, "error");
    }
  }

  async function openDetailModal(obsId) {
    const modal = document.getElementById("obs-modal");
    const titleEl = document.getElementById("modal-title");
    const bodyEl = document.getElementById("modal-body");
    if (!modal || !bodyEl) return;

    try {
      const [obs, evals] = await Promise.all([
        window.AstroAPI.getObservation(obsId),
        window.AstroAPI.getEvaluations(obsId),
      ]);

      titleEl.textContent = `${obs.corps_celeste_designation} (${obs.corps_celeste_nom}) — ${obs.titre}`;
      const evalHtml = evals.length
        ? evals
            .map(
              (ev) => `
              <div class="panel" style="padding:12px; margin-bottom:10px; background:var(--bg-input);">
                <div style="display:flex; justify-content:space-between; margin-bottom:6px;">
                  <strong>${escapeHtml(ev.evaluateur_nom)}</strong>
                  <span class="mono" style="color:var(--accent-cyan); font-weight:600;">${ev.note}/100</span>
                </div>
                <p style="color:var(--text-secondary); font-size:13px;">${escapeHtml(ev.commentaire)}</p>
                <div class="mono" style="font-size:11px; color:var(--text-muted); margin-top:6px;">${escapeHtml(ev.date_evaluation)}</div>
              </div>`
            )
            .join("")
        : `<p style="color:var(--text-muted);">Aucune évaluation scientifique enregistrée pour le moment.</p>`;

      bodyEl.innerHTML = `
        <img src="${escapeHtml(window.AstroAPI.resolveMediaUrl(obs.image_url))}" alt="${escapeHtml(obs.titre)}" class="modal-hero-img">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
          <span>Auteur : <strong>${escapeHtml(obs.auteur_nom)}</strong> <span class="author-handle">${escapeHtml(makeHandle(obs.auteur_nom))}</span></span>
          <span class="mono" style="font-size:12px; color:var(--text-secondary);">Acquise le ${escapeHtml(obs.date_acquisition)}</span>
        </div>
        <div class="obs-meta" style="margin-bottom:14px;">
          <span>RA : ${escapeHtml(obs.ra)}</span>
          <span>DEC : ${escapeHtml(obs.dec)}</span>
          <span>Exposition : ${formatExposure(obs.temps_exposition_sec)}</span>
          <span>Indice Bortle : ${obs.indice_bortle}/9</span>
          <span style="grid-column: 1 / -1;">Matériel optique : ${escapeHtml(obs.materiel_optique)}</span>
        </div>
        <p style="margin-bottom:18px; color:var(--text-secondary);">${escapeHtml(obs.notes_techniques || "Aucune note technique.")}</p>
        <h3 class="panel-title" style="margin-bottom:10px;">Commentaires &amp; notes des chercheurs (${evals.length})</h3>
        ${evalHtml}
      `;
      modal.classList.add("open");
      modal.setAttribute("aria-hidden", "false");
    } catch (err) {
      showToast(err.detail || err.message, "error");
    }
  }

  function bindEvents() {
    document.querySelectorAll("#category-pills .pill-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#category-pills .pill-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        activeCategory = btn.dataset.type || "";
        loadObservations();
      });
    });

    document.getElementById("sort-select")?.addEventListener("change", (e) => {
      sortMode = e.target.value;
      loadObservations();
    });

    window.addEventListener("astro:global-search", (e) => {
      searchQuery = e.detail || "";
      loadObservations();
    });

    window.addEventListener("astro:user-changed", loadObservations);

    const modal = document.getElementById("obs-modal");
    const closeModal = () => {
      modal?.classList.remove("open");
      modal?.setAttribute("aria-hidden", "true");
    };
    document.getElementById("modal-close")?.addEventListener("click", closeModal);
    modal?.addEventListener("click", (e) => {
      if (e.target === modal) closeModal();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && modal?.classList.contains("open")) closeModal();
    });
  }

  document.addEventListener("DOMContentLoaded", async () => {
    const params = new URLSearchParams(window.location.search);
    if (params.get("q")) searchQuery = params.get("q");

    await window.AstroLayout.init("explorer", "Explorateur");
    await loadCatalogueMap();
    bindEvents();
    await loadObservations();
  });
})();
