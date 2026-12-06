/**
 * AstroTrack — Logique de `validation.html` (Console Chercheur).
 */

(function () {
  const { escapeHtml, formatExposure, renderStatusBadge, showToast, showAlertBanner, clearAlertBanner } =
    window.AstroLayout;

  function updateRoleNotice() {
    const active = window.AstroAPI.getActiveUser();
    const el = document.getElementById("validation-role-banner");
    if (!el) return;
    if (active.role === "CHERCHEUR") {
      el.style.color = "var(--accent-emerald)";
      el.textContent = `✓ Mode Chercheur actif (${active.nom})`;
    } else {
      el.style.color = "var(--accent-amber)";
      el.textContent = `⚠ Connecté en AMATEUR (${active.nom}) — Basculez sur un Chercheur en haut à droite pour évaluer`;
    }
  }

  async function loadSubmittedQueue() {
    const container = document.getElementById("validation-list");
    if (!container) return;
    updateRoleNotice();

    const active = window.AstroAPI.getActiveUser();
    if (active.role !== "CHERCHEUR" && active.role !== "ADMIN") {
      container.innerHTML = `
        <div class="panel empty-state" style="padding: 48px 24px;">
          <div style="font-size: 32px; margin-bottom: 10px;">🔒</div>
          <h3 class="panel-title" style="margin-bottom: 8px;">Console réservée aux Chercheurs Scientifiques</h3>
          <p style="color: var(--text-secondary); max-width: 480px; margin: 0 auto 16px;">
            Vous êtes actuellement connecté en tant qu'<strong>Astronome Amateur</strong> (${escapeHtml(active.nom)}).
            Cliquez sur votre profil en bas à gauche pour basculer sur un compte <strong>Chercheur</strong>.
          </p>
          <a href="index.html" class="btn btn-primary btn-sm">Retour à l'Explorateur</a>
        </div>`;
      return;
    }

    try {
      const submitted = await window.AstroAPI.getObservations({ statut: "SOUMISE" });
      if (!submitted.length) {
        container.innerHTML = `<div class="empty-state">Aucune observation en attente de validation scientifique.</div>`;
        return;
      }

      const evalLists = await Promise.all(
        submitted.map((obs) => window.AstroAPI.getEvaluations(obs.id))
      );

      container.innerHTML = submitted
        .map((obs, idx) => {
          const evals = evalLists[idx] || [];
          const isOwn = obs.auteur_id === active.id;
          const canCertify = obs.nb_evaluations >= 2 && obs.note_moyenne !== null && obs.note_moyenne >= 70;

          const evalItems = evals.length
            ? evals
                .map(
                  (ev) => `
                  <div style="padding:10px 12px; background:var(--bg-input); border:1px solid var(--border-subtle); border-radius:8px; margin-bottom:8px;">
                    <div style="display:flex; justify-content:space-between; font-size:13px;">
                      <strong>${escapeHtml(ev.evaluateur_nom)}</strong>
                      <span class="mono" style="color:${ev.note >= 70 ? "var(--accent-emerald)" : "var(--accent-amber)"}; font-weight:600;">${ev.note}/100</span>
                    </div>
                    <p style="color:var(--text-secondary); font-size:12.5px; margin-top:4px;">${escapeHtml(ev.commentaire)}</p>
                  </div>`
                )
                .join("")
            : `<p style="color:var(--text-muted); font-size:13px;">Aucune évaluation enregistrée.</p>`;

          return `
            <article class="panel" data-obs-id="${obs.id}">
              <div class="two-col">
                <div>
                  <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; margin-bottom:10px;">
                    <span class="object-tag">${escapeHtml(obs.corps_celeste_designation)} · ${escapeHtml(obs.corps_celeste_nom)}</span>
                    ${renderStatusBadge(obs.statut)}
                  </div>
                  <img src="${escapeHtml(window.AstroAPI.resolveMediaUrl(obs.image_url))}" alt="${escapeHtml(obs.titre)}" style="width:100%; height:200px; object-fit:cover; border-radius:10px; margin-bottom:12px;">
                  <h3 class="obs-title" style="margin-bottom:8px;">${escapeHtml(obs.titre)}</h3>
                  <div style="font-size:13px; color:var(--text-secondary); margin-bottom:10px;">
                    Auteur : <strong>${escapeHtml(obs.auteur_nom)}</strong>
                    ${isOwn ? `<span class="mono" style="color:var(--accent-crimson); margin-left:6px;">(Votre propre observation — Auto-évaluation interdite 403)</span>` : ""}
                  </div>
                  <div class="obs-meta">
                    <span>RA: ${escapeHtml(obs.ra)}</span>
                    <span>DEC: ${escapeHtml(obs.dec)}</span>
                    <span>Expo: ${formatExposure(obs.temps_exposition_sec)}</span>
                    <span>Bortle: ${obs.indice_bortle}/9</span>
                  </div>
                </div>

                <div style="display:flex; flex-direction:column; gap:14px;">
                  <div style="display:flex; justify-content:space-between; align-items:center; padding:10px 14px; background:rgba(6,10,20,0.5); border-radius:10px; border:1px solid var(--border-subtle);">
                    <div>
                      <div style="font-size:11px; text-transform:uppercase; color:var(--text-muted);">État de certification</div>
                      <div class="mono" style="font-size:14px; font-weight:600; color:${canCertify ? "var(--accent-emerald)" : "var(--accent-amber)"};">
                        ${obs.nb_evaluations}/2 éval(s) · Moyenne : ${obs.note_moyenne !== null ? `${obs.note_moyenne}/100` : "—"}
                      </div>
                    </div>
                    <span class="mono" style="font-size:11px; color:${canCertify ? "var(--accent-emerald)" : "var(--text-secondary)"};">
                      ${canCertify ? "✓ Critères atteints" : "Critères non remplis"}
                    </span>
                  </div>

                  <div>
                    <div style="font-size:12px; font-weight:600; color:var(--text-secondary); margin-bottom:8px;">Évaluations reçues</div>
                    ${evalItems}
                  </div>

                  <form class="eval-form" data-obs-id="${obs.id}" style="padding-top:10px; border-top:1px solid var(--border-subtle);">
                    <div class="form-grid" style="grid-template-columns: 120px 1fr; margin-bottom:10px;">
                      <div class="form-field">
                        <label>Note / 100</label>
                        <input class="input mono eval-note" type="number" min="0" max="100" required value="85">
                      </div>
                      <div class="form-field">
                        <label>Commentaire technique</label>
                        <input class="input eval-comment" type="text" required minlength="5" placeholder="Calibration, suivi, rapport signal/bruit...">
                      </div>
                    </div>
                    <div class="filter-group" style="justify-content:space-between;">
                      <button class="btn btn-primary btn-sm" type="submit">📝 Enregistrer l'évaluation</button>
                      <div class="filter-group">
                        <button class="btn btn-success btn-sm btn-certify" type="button" data-id="${obs.id}" data-decision="VALIDEE">✓ Certifier VALIDEE</button>
                        <button class="btn btn-danger btn-sm btn-certify" type="button" data-id="${obs.id}" data-decision="REJETEE">✕ Rejeter REJETEE</button>
                      </div>
                    </div>
                  </form>
                </div>
              </div>
            </article>`;
        })
        .join("");

      container.querySelectorAll(".eval-form").forEach((form) => {
        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          clearAlertBanner();
          const obsId = Number(form.dataset.obsId);
          const note = Number(form.querySelector(".eval-note").value);
          const commentaire = form.querySelector(".eval-comment").value.trim();

          try {
            await window.AstroAPI.createEvaluation({
              observation_id: obsId,
              note,
              commentaire,
            });
            showToast(`Évaluation (${note}/100) enregistrée sur l'observation #${obsId}.`, "success");
            await loadSubmittedQueue();
          } catch (err) {
            showAlertBanner(`[HTTP ${err.status || "Erreur"}] ${err.detail || err.message}`, "error");
            showToast(err.detail || err.message, "error");
          }
        });
      });

      container.querySelectorAll(".btn-certify").forEach((btn) => {
        btn.addEventListener("click", async () => {
          clearAlertBanner();
          const obsId = Number(btn.dataset.id);
          const decision = btn.dataset.decision;

          try {
            await window.AstroAPI.certifyObservation(obsId, decision);
            showToast(`Observation #${obsId} certifiée : ${decision}.`, "success");
            await loadSubmittedQueue();
          } catch (err) {
            showAlertBanner(`[HTTP ${err.status || "Erreur"}] ${err.detail || err.message}`, "error");
            showToast(err.detail || err.message, "error");
          }
        });
      });
    } catch (err) {
      showAlertBanner(err.detail || err.message, "error");
    }
  }

  document.addEventListener("DOMContentLoaded", async () => {
    await window.AstroLayout.init("validation", "Validation");
    window.addEventListener("astro:user-changed", loadSubmittedQueue);
    await loadSubmittedQueue();
  });
})();
