function resolveApiBase() {
  const raw = (import.meta.env.VITE_API_BASE_URL || '/api').trim().replace(/\/+$/, '');
  if (!raw || raw === '/api') {
    return '/api';
  }
  if (/^https?:\/\//i.test(raw)) {
    try {
      const parsed = new URL(raw);
      if (!parsed.pathname || parsed.pathname === '/') {
        return `${raw}/api`;
      }
    } catch {
      // keep raw if URL parsing fails
    }
  }
  return raw;
}

const API_BASE = resolveApiBase();

export function getStoredToken() {
  return localStorage.getItem('dtai_token');
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem('dtai_token', token);
  } else {
    localStorage.removeItem('dtai_token');
  }
}

async function handleResponse(res) {
  const contentType = res.headers.get('content-type') || '';
  const data = contentType.includes('application/json') ? await res.json() : { detail: await res.text() };
  if (!res.ok) {
    const detail = typeof data?.detail === 'string'
      ? data.detail
      : data?.detail?.error || data?.detail?.setup_instructions || JSON.stringify(data?.detail || 'Request failed');
    const err = new Error(detail || `HTTP ${res.status}`);
    err.status = res.status;
    err.payload = data;
    throw err;
  }
  return data;
}

export async function apiRequest(path, { method = 'GET', body = null, isFormData = false } = {}) {
  const headers = {};
  const token = getStoredToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (body && !isFormData) {
    headers['Content-Type'] = 'application/json';
  }
  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body ? (isFormData ? body : JSON.stringify(body)) : undefined,
  });
  return handleResponse(res);
}

export const api = {
  health: () => apiRequest('/health'),
  dbHealth: () => apiRequest('/database/health'),
  languages: () => apiRequest('/languages'),
  evaluations: () => apiRequest('/models/evaluations'),

  register: (payload) => apiRequest('/auth/register', { method: 'POST', body: payload }),
  login: (payload) => apiRequest('/auth/login', { method: 'POST', body: payload }),
  logout: () => apiRequest('/auth/logout', { method: 'POST' }),
  getMe: () => apiRequest('/auth/me'),
  updateMe: (payload) => apiRequest('/auth/me', { method: 'PATCH', body: payload }),

  analyzeNews: (payload) => apiRequest('/news/analyze', { method: 'POST', body: payload }),
  analyzeNewsFile: (formData) => apiRequest('/news/analyze-file', { method: 'POST', body: formData, isFormData: true }),
  analyzeAudio: (formData) => apiRequest('/audio/analyze', { method: 'POST', body: formData, isFormData: true }),
  analyzeLink: (payload) => apiRequest('/links/analyze', { method: 'POST', body: payload }),
  analyzeMedia: (formData) => apiRequest('/media/analyze', { method: 'POST', body: formData, isFormData: true }),
  analyzeQr: (formData) => apiRequest('/qr/analyze', { method: 'POST', body: formData, isFormData: true }),
  verifyFact: (payload) => apiRequest('/factcheck/verify', { method: 'POST', body: payload }),
  analyzeStudentOffer: (payload) => apiRequest('/studentshield/analyze', { method: 'POST', body: payload }),

  assistantChat: (payload) => apiRequest('/assistant/chat', { method: 'POST', body: payload }),
  assistantHistory: (sessionKey) => apiRequest(`/assistant/history/${encodeURIComponent(sessionKey)}`),
  deleteAssistantHistory: (sessionKey) => apiRequest(`/assistant/history/${encodeURIComponent(sessionKey)}`, { method: 'DELETE' }),

  submitReport: (payload) => apiRequest('/community/submit', { method: 'POST', body: payload }),
  submitReportWithEvidence: (formData) => apiRequest('/community/submit-with-evidence', { method: 'POST', body: formData, isFormData: true }),
  listReports: (status = '') => apiRequest(`/community/reports${status ? `?status=${encodeURIComponent(status)}` : ''}`),
  myReports: () => apiRequest('/community/my-reports'),

  dashboardStats: () => apiRequest('/dashboard/statistics'),
  history: () => apiRequest('/history'),
  deleteHistoryItem: (id) => apiRequest(`/history/${id}`, { method: 'DELETE' }),
  submitFeedback: (payload) => apiRequest('/feedback', { method: 'POST', body: payload }),

  adminOverview: () => apiRequest('/admin/overview'),
  adminUpdateReport: (id, payload) => apiRequest(`/admin/reports/${id}`, { method: 'PATCH', body: payload }),
};
