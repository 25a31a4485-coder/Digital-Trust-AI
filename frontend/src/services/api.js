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

export async function apiRequest(path, { method = 'GET', body = null, isFormData = false, timeoutMs = 30000 } = {}) {
  const headers = {};
  const token = getStoredToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (body && !isFormData) {
    headers['Content-Type'] = 'application/json';
  }
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: body ? (isFormData ? body : JSON.stringify(body)) : undefined,
      signal: controller.signal,
    });
    return await handleResponse(res);
  } catch (err) {
    if (err?.name === 'AbortError') {
      throw new Error('Request timed out. The server may be busy or waking up from sleep; please retry in a few seconds.');
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

export function resolveAttachmentUrl(attachmentPath) {
  if (!attachmentPath) return '';
  if (/^(https?:\/\/|blob:|data:)/i.test(attachmentPath)) {
    return attachmentPath;
  }
  if (attachmentPath.startsWith('/api/')) {
    return `${API_BASE}${attachmentPath.slice(4)}`;
  }
  return `${API_BASE}${attachmentPath.startsWith('/') ? '' : '/'}${attachmentPath}`;
}

export function uploadWithProgress(path, formData, onProgress, { timeoutMs = 120000 } = {}) {
  if (typeof onProgress !== 'function') {
    return apiRequest(path, { method: 'POST', body: formData, isFormData: true, timeoutMs });
  }
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open('POST', `${API_BASE}${path}`);
    xhr.timeout = timeoutMs;
    const token = getStoredToken();
    if (token) {
      xhr.setRequestHeader('Authorization', `Bearer ${token}`);
    }
    xhr.upload.onprogress = (evt) => {
      if (evt.lengthComputable && evt.total > 0) {
        onProgress(Math.min(100, Math.round((evt.loaded / evt.total) * 100)));
      }
    };
    xhr.onload = () => {
      let data;
      try {
        data = xhr.responseText ? JSON.parse(xhr.responseText) : {};
      } catch {
        data = { detail: xhr.responseText || `HTTP ${xhr.status}` };
      }
      if (xhr.status >= 200 && xhr.status < 300) {
        onProgress(100);
        resolve(data);
      } else {
        const detail = typeof data?.detail === 'string'
          ? data.detail
          : data?.detail?.error || data?.detail?.setup_instructions || JSON.stringify(data?.detail || 'Request failed');
        const err = new Error(detail || `HTTP ${xhr.status}`);
        err.status = xhr.status;
        err.payload = data;
        reject(err);
      }
    };
    xhr.ontimeout = () => reject(new Error('Upload timed out. Please try a smaller file or retry shortly.'));
    xhr.onerror = () => reject(new Error('Network error while uploading file.'));
    xhr.send(formData);
  });
}

export async function runBackgroundJob(
  submitFn,
  formData,
  { onUploadProgress, onStageChange, pollIntervalMs = 650, maxWaitMs = 180000 } = {}
) {
  if (onStageChange) {
    onStageChange({ status: 'uploading', stage: 'Uploading file to server', progress: 0 });
  }
  const initial = await submitFn(formData, onUploadProgress);
  if (!initial?.job_id) {
    return initial;
  }
  if (onStageChange) {
    onStageChange(initial);
  }
  const deadline = Date.now() + maxWaitMs;
  let transientErrors = 0;

  while (Date.now() < deadline) {
    await new Promise((r) => setTimeout(r, pollIntervalMs));
    try {
      const statusObj = await apiRequest(`/jobs/${encodeURIComponent(initial.job_id)}`, { timeoutMs: 12000 });
      transientErrors = 0;
      if (onStageChange) {
        onStageChange(statusObj);
      }
      if (statusObj.status === 'completed') {
        return statusObj.result;
      }
      if (statusObj.status === 'failed') {
        throw new Error(statusObj.error || 'Analysis failed.');
      }
    } catch (err) {
      if (err?.status === 404 || err?.status === 400 || err?.status === 422 || !String(err?.message || '').includes('timed out')) {
        if (err?.status && err.status < 500) {
          throw err;
        }
      }
      transientErrors += 1;
      if (transientErrors >= 4) {
        throw err;
      }
    }
  }
  throw new Error('Analysis timed out while waiting for background job completion.');
}

export const api = {
  health: () => apiRequest('/health', { timeoutMs: 15000 }),
  dbHealth: () => apiRequest('/database/health', { timeoutMs: 15000 }),
  languages: () => apiRequest('/languages'),
  evaluations: () => apiRequest('/models/evaluations'),
  modelsStatus: () => apiRequest('/models/status'),
  modelsMetrics: () => apiRequest('/models/metrics'),

  register: (payload) => apiRequest('/auth/register', { method: 'POST', body: payload, timeoutMs: 30000 }),
  login: (payload) => apiRequest('/auth/login', { method: 'POST', body: payload, timeoutMs: 30000 }),
  logout: () => apiRequest('/auth/logout', { method: 'POST', timeoutMs: 15000 }),
  getMe: () => apiRequest('/auth/me', { timeoutMs: 15000 }),
  updateMe: (payload) => apiRequest('/auth/me', { method: 'PATCH', body: payload }),

  analyzeNews: (payload) => apiRequest('/news/analyze', { method: 'POST', body: payload }),
  analyzeNewsFile: (formData) => apiRequest('/news/analyze-file', { method: 'POST', body: formData, isFormData: true }),
  analyzeAudio: (formData, onProgress) => uploadWithProgress('/audio/analyze', formData, onProgress),
  submitAudioJob: (formData, onProgress) => uploadWithProgress('/jobs/audio', formData, onProgress),
  analyzeLink: (payload) => apiRequest('/links/analyze', { method: 'POST', body: payload }),
  analyzeMedia: (formData, onProgress) => uploadWithProgress('/media/analyze', formData, onProgress),
  submitMediaJob: (formData, onProgress) => uploadWithProgress('/jobs/media', formData, onProgress),
  getJobStatus: (jobId) => apiRequest(`/jobs/${encodeURIComponent(jobId)}`, { timeoutMs: 12000 }),
  runBackgroundJob,
  analyzeQr: (formData, onProgress) => uploadWithProgress('/qr/analyze', formData, onProgress),
  verifyFact: (payload) => apiRequest('/factcheck/verify', { method: 'POST', body: payload }),
  analyzeStudentOffer: (payload) => apiRequest('/studentshield/analyze', { method: 'POST', body: payload }),
  analyzeStudentOfferWithPhoto: (formData, onProgress) => uploadWithProgress('/studentshield/analyze-with-photo', formData, onProgress),

  assistantChat: (payload) => apiRequest('/assistant/chat', { method: 'POST', body: payload }),
  assistantChatWithPhoto: (formData, onProgress) => uploadWithProgress('/assistant/chat-with-photo', formData, onProgress),
  assistantHistory: (sessionKey) => apiRequest(`/assistant/history/${encodeURIComponent(sessionKey)}`),
  deleteAssistantHistory: (sessionKey) => apiRequest(`/assistant/history/${encodeURIComponent(sessionKey)}`, { method: 'DELETE' }),

  submitReport: (payload) => apiRequest('/community/submit', { method: 'POST', body: payload }),
  submitReportWithEvidence: (formData, onProgress) => uploadWithProgress('/community/submit-with-evidence', formData, onProgress),
  listReports: (status = '') => apiRequest(`/community/reports${status ? `?status=${encodeURIComponent(status)}` : ''}`),
  myReports: () => apiRequest('/community/my-reports'),

  dashboardStats: () => apiRequest('/dashboard/statistics'),
  history: () => apiRequest('/history'),
  deleteHistoryItem: (id) => apiRequest(`/history/${id}`, { method: 'DELETE' }),
  submitFeedback: (payload) => apiRequest('/feedback', { method: 'POST', body: payload }),

  adminOverview: () => apiRequest('/admin/overview'),
  adminUpdateReport: (id, payload) => apiRequest(`/admin/reports/${id}`, { method: 'PATCH', body: payload }),
  adminRetrainModels: (target = 'all') => apiRequest(`/admin/models/retrain?target=${encodeURIComponent(target)}`, { method: 'POST', timeoutMs: 120000 }),
};
