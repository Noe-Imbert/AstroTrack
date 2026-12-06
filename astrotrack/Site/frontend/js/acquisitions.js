/**
 * AstroTrack — Logique de `acquisitions.html` (Mes Photos : grille épurée + modales).
 */

(function () {
  const { escapeHtml, formatExposure, renderStatusBadge, showToast, showAlertBanner, clearAlertBanner } =
    window.AstroLayout;

  const DEFAULT_PHOTO_BY_CODE = {
    M31: "/photos/obs_2_corps_2.jpg",
    M42: "/photos/obs_1_corps_1.jpg",
    "NGC 2237": "/photos/obs_5_corps_6.jpg",
    M51: "/photos/obs_3_corps_7.jpg",
    M45: "/photos/obs_6_corps_9.jpg",
    M57: "/photos/obs_10_corps_3.jpg",
    JUP: "/photos/obs_12_corps_4.jpg",
    M13: "/photos/obs_23_corps_9.jpg",
    M8: "/photos/obs_5_corps_6.jpg",
    SAT: "/photos/obs_17_corps_8.jpg",
    LUNE: "/photos/obs_51_corps_10.jpg",
  };

  let corpsCache = [];
  let myObservations = [];
  let activeStatutFilter = "";

  function setDefaultDate() {
    const dateInput = document.getElementById("obs-date");
    if (dateInput && !dateInput.value) {
      dateInput.value = new Date().toISOString().slice(0, 10);
    }
  }

  function renderCatalogueOptions(selectedId = null) {
    const select = document.getElementById("obs-corps");
    if (!select) return;
    select.innerHTML = corpsCache
      .map(
        (c) =>
          `<option value="${c.id}">${escapeHtml(c.designation)} — ${escapeHtml(c.nom_commun)}</option>`
      )
      .join("");
    if (selectedId) {
      select.value = String(selectedId);
    }
    applyReferenceCoords();
  }

  async function loadCatalogue() {
    corpsCache = await window.AstroAPI.getCorpsCelestes();
    renderCatalogueOptions();
  }

  function applyReferenceCoords() {
    const select = document.getElementById("obs-corps");
    const editId = document.getElementById("obs-edit-id")?.value;
    if (!select || editId) return;
    const chosen = corpsCache.find((c) => c.id === Number(select.value));
    if (!chosen) return;
    document.getElementById("obs-ra").value = chosen.ra_ref;
    document.getElementById("obs-dec").value = chosen.dec_ref;
  }

  function openModal(id) {
    const modal = document.getElementById(id);
    modal?.classList.add("open");
    modal?.setAttribute("aria-hidden", "false");
  }

  function closeModal(id) {
    const modal = document.getElementById(id);
    modal?.classList.remove("open");
    modal?.setAttribute("aria-hidden", "true");
  }

  function toggleNewCorpsBox(show) {
    const box = document.getElementById("new-corps-box");
    if (!box) return;
    box.style.display = show ? "block" : "none";
  }

  function updatePhotoPreview(url) {
    const img = document.getElementById("obs-photo-preview");
    if (!img) return;
    if (url) {
      img.src = window.AstroAPI.resolveMediaUrl(url);
      img.style.display = "block";
    } else {
      img.src = "";
      img.style.display = "none";
    }
  }

  function resetForm() {
    document.getElementById("obs-form")?.reset();
    document.getElementById("obs-edit-id").value = "";
    document.getElementById("obs-current-image").value = "";
    document.getElementById("form-heading").textContent =
      "Nouvelle publication astrophotographique";
    document.getElementById("btn-save-submit").style.display = "inline-flex";
    toggleNewCorpsBox(false);
    updatePhotoPreview("");
    setDefaultDate();
    applyReferenceCoords();
  }

  function openCreateModal() {
    resetForm();
    openModal("obs-form-modal");
  }

  function startEdit(obsId) {
    const obs = myObservations.find((o) => o.id === obsId);
    if (!obs) return;
    closeModal("acq-detail-modal");
    toggleNewCorpsBox(false);
    document.getElementById("obs-edit-id").value = String(obs.id);
    document.getElementById("obs-current-image").value = obs.image_url;
    document.getElementById("obs-titre").value = obs.titre;
    document.getElementById("obs-corps").value = String(obs.corps_celeste_id);
    document.getElementById("obs-ra").value = obs.ra;
    document.getElementById("obs-dec").value = obs.dec;
    document.getElementById("obs-expo").value = obs.temps_exposition_sec;
    document.getElementById("obs-bortle").value = obs.indice_bortle;
    document.getElementById("obs-optique").value = obs.materiel_optique;
    document.getElementById("obs-date").value = obs.date_acquisition;
    document.getElementById("obs-notes").value = obs.notes_techniques;
    document.getElementById("obs-photo-file").value = "";
    updatePhotoPreview(obs.image_url);
    document.getElementById("form-heading").textContent = `Édition du brouillon #${obs.id}`;
    document.getElementById("btn-save-submit").style.display = "none";
    openModal("obs-form-modal");
  }

  async function handleCreateNewCorps() {
    const designation = document.getElementById("nc-designation").value.trim();
    const nom_commun = document.getElementById("nc-nom").value.trim();
    const type_objet = document.getElementById("nc-type").value;
    const constellation = document.getElementById("nc-constellation").value.trim() || "Non renseignée";
    const ra_ref = document.getElementById("nc-ra").value.trim();
    const dec_ref = document.getElementById("nc-dec").value.trim();

    if (!designation || !nom_commun || !ra_ref || !dec_ref) {
      showToast("Renseignez code catalogue, nom commun, RA et DEC.", "warning");
      return;
    }

    try {
      const created = await window.AstroAPI.createCorpsCeleste({
        designation,
        nom_commun,
        type_objet,
        constellation,
        ra_ref,
        dec_ref,
        magnitude: 6.0,
      });
      corpsCache.push(created);
      renderCatalogueOptions(created.id);
      document.getElementById("obs-ra").value = created.ra_ref;
      document.getElementById("obs-dec").value = created.dec_ref;
      toggleNewCorpsBox(false);
      ["nc-designation", "nc-nom", "nc-constellation", "nc-ra", "nc-dec"].forEach((id) => {
        document.getElementById(id).value = "";
      });
      showToast(`Objet ${created.designation} ajouté au catalogue !`, "success");
    } catch (err) {
      showAlertBanner(err.detail || err.message, "error");
      showToast(err.detail || err.message, "error");
    }
  }

  async function resolveImageUrlForSubmit() {
    const fileInput = document.getElementById("obs-photo-file");
    const file = fileInput?.files?.[0];
    if (file) {
      const uploaded = await window.AstroAPI.uploadPhoto(file);
      return uploaded.image_url;
    }

    const existing = document.getElementById("obs-current-image").value;
    if (existing) return existing;

    const corpsId = Number(document.getElementById("obs-corps").value);
    const corps = corpsCache.find((c) => c.id === corpsId);
    return (corps && DEFAULT_PHOTO_BY_CODE[corps.designation]) || "/photos/obs_2_corps_2.jpg";
  }

  async function saveObservation(statut) {
    clearAlertBanner();
    const form = document.getElementById("obs-form");
    if (!form.reportValidity()) return;

    const editId = document.getElementById("obs-edit-id").value;

    try {
      const image_url = await resolveImageUrlForSubmit();
      const payload = {
        titre: document.getElementById("obs-titre").value.trim(),
        corps_celeste_id: Number(document.getElementById("obs-corps").value),
        ra: document.getElementById("obs-ra").value.trim(),
        dec: document.getElementById("obs-dec").value.trim(),
        temps_exposition_sec: Number(document.getElementById("obs-expo").value),
        materiel_optique: document.getElementById("obs-optique").value.trim(),
        indice_bortle: Number(document.getElementById("obs-bortle").value),
        date_acquisition: document.getElementById("obs-date").value,
        image_url,
        notes_techniques: document.getElementById("obs-notes").value.trim(),
        statut,
      };

      if (editId) {
        delete payload.statut;
        await window.AstroAPI.updateObservation(Number(editId), payload);
        showToast("Brouillon mis à jour avec succès.", "success");
      } else {
        await window.AstroAPI.createObservation(payload);
        showToast(
          statut === "SOUMISE"
            ? "Publication créée et soumise à la validation scientifique."
            : "Brouillon enregistré dans votre espace privé (RLS).",
          "success"
        );
      }
      closeModal("obs-form-modal");
      resetForm();
      await loadMyObservations();
    } catch (err) {
      showAlertBanner(err.detail || err.message, "error");
      showToast(err.detail || err.message, "error");
    }
  }

  async function openDetailModal(obsId) {
    const titleEl = document.getElementById("acq-detail-title");
    const bodyEl = document.getElementById("acq-detail-body");
    if (!titleEl || !bodyEl) return;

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
                <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
                  <strong>${escapeHtml(ev.evaluateur_nom)}</strong>
                  <span class="mono" style="color:var(--accent-cyan); font-weight:600;">${ev.note}/100</span>
                </div>
                <p style="color:var(--text-secondary); font-size:13px;">${escapeHtml(ev.commentaire)}</p>
                <div class="mono" style="font-size:11px; color:var(--text-muted); margin-top:4px;">${escapeHtml(ev.date_evaluation)}</div>
              </div>`
            )
            .join("")
        : `<p style="color:var(--text-muted); font-size:13px;">Aucune évaluation scientifique enregistrée.</p>`;

      const draftActions =
        obs.statut === "BROUILLON"
          ? `
            <div class="filter-group" style="margin-bottom: 18px; justify-content: flex-end;">
              <button id="detail-btn-edit" class="btn btn-ghost btn-sm" type="button">✏️ Éditer</button>
              <button id="detail-btn-submit" class="btn btn-success btn-sm" type="button">🚀 Soumettre aux chercheurs</button>
              <button id="detail-btn-delete" class="btn btn-danger btn-sm" type="button">🗑️ Supprimer</button>
            </div>`
          : "";

      bodyEl.innerHTML = `
        <img src="${escapeHtml(window.AstroAPI.resolveMediaUrl(obs.image_url))}" alt="${escapeHtml(obs.titre)}" class="modal-hero-img">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
          <span class="mono" style="font-size:12px; color:var(--text-secondary);">Acquise le ${escapeHtml(obs.date_acquisition)}</span>
          ${renderStatusBadge(obs.statut)}
        </div>
        <div class="obs-meta" style="margin-bottom:14px;">
          <span>RA : ${escapeHtml(obs.ra)}</span>
          <span>DEC : ${escapeHtml(obs.dec)}</span>
          <span>Exposition : ${formatExposure(obs.temps_exposition_sec)}</span>
          <span>Indice Bortle : ${obs.indice_bortle}/9</span>
          <span style="grid-column: 1 / -1;">Matériel optique : ${escapeHtml(obs.materiel_optique)}</span>
        </div>
        <p style="color:var(--text-secondary); margin-bottom:16px;">${escapeHtml(obs.notes_techniques || "Aucune note technique.")}</p>
        ${draftActions}
        <h3 class="panel-title" style="margin-bottom:10px;">Évaluations (${evals.length})</h3>
        ${evalHtml}
      `;

      bodyEl.querySelector("#detail-btn-edit")?.addEventListener("click", () => startEdit(obs.id));
      bodyEl.querySelector("#detail-btn-submit")?.addEventListener("click", async () => {
        try {
          await window.AstroAPI.submitObservation(obs.id);
          closeModal("acq-detail-modal");
          showToast("Observation soumise aux chercheurs !", "success");
          await loadMyObservations();
        } catch (err) {
          showAlertBanner(err.detail || err.message, "error");
        }
      });
      bodyEl.querySelector("#detail-btn-delete")?.addEventListener("click", async () => {
        try {
          await window.AstroAPI.deleteObservation(obs.id);
          closeModal("acq-detail-modal");
          showToast("Brouillon supprimé.", "info");
          await loadMyObservations();
        } catch (err) {
          showAlertBanner(err.detail || err.message, "error");
        }
      });

      openModal("acq-detail-modal");
    } catch (err) {
      showToast(err.detail || err.message, "error");
    }
  }

  function renderGrid() {
    const grid = document.getElementById("my-obs-grid");
    if (!grid) return;

    const active = window.AstroAPI.getActiveUser();
    const filtered = activeStatutFilter
      ? myObservations.filter((o) => o.statut === activeStatutFilter)
      : myObservations;

    if (!filtered.length) {
      grid.innerHTML = `
        <div class="empty-state" style="grid-column: 1 / -1;">
          ${
            myObservations.length
              ? "Aucune photo ne correspond à ce filtre de statut."
              : `Aucune publication pour ${escapeHtml(active.nom)}. Cliquez sur « + Nouvelle publication » pour commencer.`
          }
        </div>`;
      return;
    }

    grid.innerHTML = filtered
      .map(
        (obs) => `
        <article class="gallery-card acq-tile" data-obs-id="${obs.id}" tabindex="0" role="button" aria-label="${escapeHtml(obs.titre)}">
          <img src="${escapeHtml(window.AstroAPI.resolveMediaUrl(obs.image_url))}" alt="${escapeHtml(obs.titre)}" loading="lazy">
          <div class="gallery-card-overlay">
            <div class="gallery-card-top">
              <span class="object-tag">${escapeHtml(obs.corps_celeste_designation)}</span>
              ${renderStatusBadge(obs.statut)}
            </div>
            <div class="gallery-card-caption">
              <div class="gallery-card-title">${escapeHtml(obs.titre)}</div>
              <div class="mono" style="font-size:11.5px; color:var(--text-secondary);">
                ${escapeHtml(obs.date_acquisition)} · ${formatExposure(obs.temps_exposition_sec)}${obs.note_moyenne !== null ? ` · ★ ${obs.note_moyenne}/100` : ""}
              </div>
            </div>
          </div>
        </article>`
      )
      .join("");

    grid.querySelectorAll(".acq-tile").forEach((card) => {
      card.addEventListener("click", () => openDetailModal(Number(card.dataset.obsId)));
      card.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          openDetailModal(Number(card.dataset.obsId));
        }
      });
    });
  }

  async function loadMyObservations() {
    const active = window.AstroAPI.getActiveUser();
    const kpiGrid = document.getElementById("acq-kpis");

    try {
      myObservations = await window.AstroAPI.getObservations({ auteur_id: active.id });
      const counts = {
        BROUILLON: myObservations.filter((o) => o.statut === "BROUILLON").length,
        SOUMISE: myObservations.filter((o) => o.statut === "SOUMISE").length,
        VALIDEE: myObservations.filter((o) => o.statut === "VALIDEE").length,
        REJETEE: myObservations.filter((o) => o.statut === "REJETEE").length,
      };

      if (kpiGrid) {
        kpiGrid.innerHTML = `
          <div class="kpi-card"><span class="kpi-label">Brouillons privés (RLS)</span><span class="kpi-value">${counts.BROUILLON}</span><span class="kpi-sub">Visibles uniquement par vous</span></div>
          <div class="kpi-card"><span class="kpi-label">En attente (Soumises)</span><span class="kpi-value">${counts.SOUMISE}</span><span class="kpi-sub">File des chercheurs</span></div>
          <div class="kpi-card"><span class="kpi-label">Certifiées Validées</span><span class="kpi-value" style="color:var(--accent-emerald);">${counts.VALIDEE}</span><span class="kpi-sub">Catalogue scientifique</span></div>
          <div class="kpi-card"><span class="kpi-label">Rejetées</span><span class="kpi-value" style="color:var(--accent-crimson);">${counts.REJETEE}</span><span class="kpi-sub">À réacquérir</span></div>
        `;
      }

      renderGrid();
    } catch (err) {
      showToast(err.detail || err.message, "error");
    }
  }

  function bindModalClose(modalId, closeBtnId) {
    const modal = document.getElementById(modalId);
    document.getElementById(closeBtnId)?.addEventListener("click", () => closeModal(modalId));
    modal?.addEventListener("click", (e) => {
      if (e.target === modal) closeModal(modalId);
    });
  }

  document.addEventListener("DOMContentLoaded", async () => {
    await window.AstroLayout.init("acquisitions", "Mes Photos");
    setDefaultDate();
    await loadCatalogue();

    document.getElementById("btn-new-obs")?.addEventListener("click", openCreateModal);
    document.getElementById("obs-corps")?.addEventListener("change", applyReferenceCoords);
    document.getElementById("btn-toggle-new-corps")?.addEventListener("click", () => {
      const box = document.getElementById("new-corps-box");
      toggleNewCorpsBox(box?.style.display === "none");
    });
    document.getElementById("btn-cancel-new-corps")?.addEventListener("click", () => toggleNewCorpsBox(false));
    document.getElementById("btn-create-corps")?.addEventListener("click", handleCreateNewCorps);

    document.getElementById("obs-photo-file")?.addEventListener("change", (e) => {
      const file = e.target.files?.[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = (ev) => {
        const img = document.getElementById("obs-photo-preview");
        if (img) {
          img.src = ev.target.result;
          img.style.display = "block";
        }
      };
      reader.readAsDataURL(file);
    });

    document.getElementById("obs-form")?.addEventListener("submit", (e) => {
      e.preventDefault();
      saveObservation("BROUILLON");
    });
    document.getElementById("btn-save-submit")?.addEventListener("click", () => {
      saveObservation("SOUMISE");
    });
    document.getElementById("btn-reset-form")?.addEventListener("click", () => {
      resetForm();
      closeModal("obs-form-modal");
    });

    document.querySelectorAll("#acq-status-pills .pill-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#acq-status-pills .pill-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        activeStatutFilter = btn.dataset.statut || "";
        renderGrid();
      });
    });

    bindModalClose("obs-form-modal", "obs-form-close");
    bindModalClose("acq-detail-modal", "acq-detail-close");

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        closeModal("obs-form-modal");
        closeModal("acq-detail-modal");
      }
    });

    window.addEventListener("astro:user-changed", () => {
      closeModal("obs-form-modal");
      closeModal("acq-detail-modal");
      resetForm();
      loadMyObservations();
    });

    await loadMyObservations();
  });
})();
