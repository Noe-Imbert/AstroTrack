/**
 * AstroTrack — Client HTTP centralisé (`api.js`).
 *
 * Responsabilités :
 * - Encapsuler `fetch()` vers l'API REST FastAPI.
 * - Injecter automatiquement les headers `X-User-Id` et `X-User-Role` lus depuis `localStorage`.
 * - Intercepter et remonter proprement les erreurs HTTP (400, 403, 404) avec leur message métier.
 */

(function () {
  const STORAGE_KEY = "astrotrack_active_user";
  const DEFAULT_USER = {
    id: 1,
    nom: "Lucas Moreau",
    role: "AMATEUR",
  };

  // Si la page est servie par FastAPI (http://127.0.0.1:8000), on utilise le même origin.
  // Si ouverte directement via file:// ou un serveur statique tiers, on pointe sur 127.0.0.1:8000.
  const API_BASE =
    window.location.protocol === "file:" || window.location.port !== "8000"
      ? "http://127.0.0.1:8000"
      : "";

  class ApiError extends Error {
    constructor(status, detail) {
      super(detail || `Erreur HTTP ${status}`);
      this.name = "ApiError";
      this.status = status;
      this.detail = detail || `Erreur HTTP ${status}`;
    }
  }

  function getActiveUser() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return { ...DEFAULT_USER };
      const parsed = JSON.parse(raw);
      if (parsed && parsed.id && parsed.role) return parsed;
    } catch (_err) {
      // ignore storage errors
    }
    return { ...DEFAULT_USER };
  }

  function setActiveUser(user) {
    const payload = {
      id: Number(user.id),
      nom: user.nom,
      role: user.role,
    };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
    return payload;
  }

  async function request(path, options = {}) {
    const activeUser = getActiveUser();
    const headers = {
      "Content-Type": "application/json",
      "X-User-Id": String(activeUser.id),
      "X-User-Role": String(activeUser.role),
      ...(options.headers || {}),
    };

    const response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });

    if (response.status === 204) {
      return null;
    }

    let data = null;
    try {
      data = await response.json();
    } catch (_err) {
      data = null;
    }

    if (!response.ok) {
      const detail =
        (data && (data.detail || data.message)) ||
        `Erreur serveur (${response.status})`;
      throw new ApiError(response.status, detail);
    }

    return data;
  }

  function buildQuery(params = {}) {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined && val !== null && val !== "") {
        qs.set(key, String(val));
      }
    });
    const str = qs.toString();
    return str ? `?${str}` : "";
  }

  function resolveMediaUrl(url) {
    if (!url) return "";
    if (url.startsWith("/") && API_BASE) {
      return `${API_BASE}${url}`;
    }
    return url;
  }

  window.AstroAPI = {
    ApiError,
    resolveMediaUrl,
    getActiveUser,
    setActiveUser,

    getUsers: () => request("/api/utilisateurs"),
    getCorpsCelestes: () => request("/api/corps-celestes"),
    createCorpsCeleste: (payload) =>
      request("/api/corps-celestes", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    uploadPhoto: async (file) => {
      const activeUser = getActiveUser();
      const formData = new FormData();
      formData.append("file", file);
      const response = await fetch(`${API_BASE}/api/photos/upload`, {
        method: "POST",
        headers: {
          "X-User-Id": String(activeUser.id),
          "X-User-Role": String(activeUser.role),
        },
        body: formData,
      });
      const data = await response.json().catch(() => null);
      if (!response.ok) {
        throw new ApiError(response.status, (data && data.detail) || `Erreur upload (${response.status})`);
      }
      return data;
    },

    getObservations: (filters = {}) =>
      request(`/api/observations${buildQuery(filters)}`),
    getObservation: (obsId) => request(`/api/observations/${obsId}`),
    createObservation: (payload) =>
      request("/api/observations", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    updateObservation: (obsId, payload) =>
      request(`/api/observations/${obsId}`, {
        method: "PUT",
        body: JSON.stringify(payload),
      }),
    submitObservation: (obsId) =>
      request(`/api/observations/${obsId}/soumettre`, { method: "POST" }),
    deleteObservation: (obsId) =>
      request(`/api/observations/${obsId}`, { method: "DELETE" }),

    getEvaluations: (obsId) => request(`/api/observations/${obsId}/evaluations`),
    createEvaluation: (payload) =>
      request("/api/evaluations", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    certifyObservation: (obsId, decision, motif = null) =>
      request(`/api/observations/${obsId}/certifier`, {
        method: "POST",
        body: JSON.stringify({ decision, motif }),
      }),

    getStatistiques: () => request("/api/statistiques"),
    getProfil: (userId) => request(`/api/profil/${userId}`),

    getNotifications: () => request("/api/notifications"),
    markNotificationRead: (notifId) =>
      request(`/api/notifications/${notifId}/lire`, { method: "POST" }),
    markAllNotificationsRead: () =>
      request("/api/notifications/lire-tout", { method: "POST" }),
  };
})();
