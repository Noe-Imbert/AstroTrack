/**
 * AstroTrack — Logique de `statistiques.html` (Observatoire Analytique).
 */

(function () {
  const { escapeHtml, showToast } = window.AstroLayout;

  async function loadStats() {
    try {
      const data = await window.AstroAPI.getStatistiques();
      const { kpis, repartition_statuts, repartition_objets, classement_amateurs, classement_chercheurs } = data;

      document.getElementById("stats-kpis").innerHTML = `
        <div class="kpi-card">
          <span class="kpi-label">Observations publiées</span>
          <span class="kpi-value">${kpis.total_observations}</span>
          <span class="kpi-sub">${kpis.nb_soumises} en attente de revue</span>
        </div>
        <div class="kpi-card">
          <span class="kpi-label">Taux de validation</span>
          <span class="kpi-value" style="color:var(--accent-emerald);">${kpis.taux_validation}%</span>
          <span class="kpi-sub">${kpis.nb_validees} validées / ${kpis.nb_rejetees} rejetées</span>
        </div>
        <div class="kpi-card">
          <span class="kpi-label">Note moyenne globale</span>
          <span class="kpi-value" style="color:var(--accent-cyan);">${kpis.note_moyenne_globale}/100</span>
          <span class="kpi-sub">${kpis.nb_evaluations} évaluations scientifiques</span>
        </div>
        <div class="kpi-card">
          <span class="kpi-label">Temps d'exposition cumulé</span>
          <span class="kpi-value">${kpis.temps_exposition_total_heures} h</span>
          <span class="kpi-sub">Intégration totale ciel profond</span>
        </div>
      `;

      const total = Math.max(kpis.total_observations, 1);
      const statutRows = [
        { label: "Validées (VALIDEE)", count: repartition_statuts.VALIDEE, color: "var(--accent-emerald)" },
        { label: "Soumises (SOUMISE)", count: repartition_statuts.SOUMISE, color: "var(--accent-cyan)" },
        { label: "Rejetées (REJETEE)", count: repartition_statuts.REJETEE, color: "var(--accent-crimson)" },
      ];
      document.getElementById("stats-statuts").innerHTML = statutRows
        .map((row) => {
          const pct = Math.round((row.count / total) * 100);
          return `
            <div>
              <div style="display:flex; justify-content:space-between; margin-bottom:6px; font-size:13px;">
                <span>${row.label}</span>
                <span class="mono">${row.count} (${pct}%)</span>
              </div>
              <div class="progress-track">
                <div class="progress-fill" style="width:${pct}%; background:${row.color};"></div>
              </div>
            </div>`;
        })
        .join("");

      document.getElementById("stats-objets-tbody").innerHTML = repartition_objets
        .map(
          (o) => `
          <tr>
            <td><strong class="mono">${escapeHtml(o.designation)}</strong> · ${escapeHtml(o.nom_commun)}</td>
            <td class="mono" style="font-size:12px;">${escapeHtml(o.type_objet)}</td>
            <td class="mono">${o.total}</td>
            <td class="mono" style="color:var(--accent-emerald);">${o.validees}</td>
            <td class="mono">${o.note_moyenne !== null ? `${o.note_moyenne}/100` : "—"}</td>
          </tr>`
        )
        .join("");

      document.getElementById("rank-amateurs-tbody").innerHTML = classement_amateurs
        .map(
          (a, i) => `
          <tr>
            <td><strong>#${i + 1} ${escapeHtml(a.nom)}</strong><br><span style="font-size:11.5px; color:var(--text-muted);">${escapeHtml(a.affiliation)}</span></td>
            <td class="mono">${a.nb_observations}</td>
            <td class="mono" style="color:var(--accent-emerald);">${a.nb_validees}</td>
            <td class="mono">${a.note_moyenne !== null ? `${a.note_moyenne}/100` : "—"}</td>
            <td class="mono" style="color:var(--accent-cyan); font-weight:600;">${a.score_reputation} pts</td>
          </tr>`
        )
        .join("");

      document.getElementById("rank-chercheurs-tbody").innerHTML = classement_chercheurs
        .map(
          (c, i) => `
          <tr>
            <td><strong>#${i + 1} ${escapeHtml(c.nom)}</strong></td>
            <td style="font-size:12px; color:var(--text-secondary);">${escapeHtml(c.affiliation)}</td>
            <td class="mono" style="color:var(--accent-violet);">${c.nb_evaluations}</td>
            <td class="mono" style="color:var(--accent-cyan); font-weight:600;">${c.score_reputation} pts</td>
          </tr>`
        )
        .join("");
    } catch (err) {
      showToast(err.detail || err.message, "error");
    }
  }

  document.addEventListener("DOMContentLoaded", async () => {
    await window.AstroLayout.init("statistiques", "Statistiques");
    window.addEventListener("astro:user-changed", loadStats);
    await loadStats();
  });
})();
