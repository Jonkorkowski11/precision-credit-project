/**
 * Percision Credit Repair — API Client
 * Centralized fetch wrapper for backend communication.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

class ApiClient {
  constructor() {
    this.baseUrl = API_BASE;
  }

  getToken() {
    if (typeof window === 'undefined') return null;
    return localStorage.getItem('access_token');
  }

  setTokens(accessToken, refreshToken) {
    localStorage.setItem('access_token', accessToken);
    localStorage.setItem('refresh_token', refreshToken);
  }

  clearTokens() {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('user');
  }

  async request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint}`;
    const token = this.getToken();

    const headers = {
      'Content-Type': 'application/json',
      ...options.headers,
    };

    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    // Remove Content-Type for FormData (browser sets it with boundary)
    if (options.body instanceof FormData) {
      delete headers['Content-Type'];
    }

    const response = await fetch(url, { ...options, headers });

    if (response.status === 401) {
      // Try token refresh
      const refreshed = await this.refreshToken();
      if (refreshed) {
        headers['Authorization'] = `Bearer ${this.getToken()}`;
        const retry = await fetch(url, { ...options, headers });
        if (!retry.ok) throw new ApiError(retry.status, await retry.json());
        return retry.json();
      }
      this.clearTokens();
      if (typeof window !== 'undefined') window.location.href = '/login';
      throw new ApiError(401, { detail: 'Session expired' });
    }

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
      throw new ApiError(response.status, error);
    }

    return response.json();
  }

  async refreshToken() {
    const refreshToken = localStorage.getItem('refresh_token');
    if (!refreshToken) return false;
    try {
      const res = await fetch(`${this.baseUrl}/api/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
      if (!res.ok) return false;
      const data = await res.json();
      localStorage.setItem('access_token', data.access_token);
      return true;
    } catch {
      return false;
    }
  }

  // --- Auth ---
  async register(data) {
    const res = await this.request('/api/auth/register', {
      method: 'POST', body: JSON.stringify(data),
    });
    this.setTokens(res.access_token, res.refresh_token);
    localStorage.setItem('user', JSON.stringify(res.user));
    return res;
  }

  async login(email, password) {
    const res = await this.request('/api/auth/login', {
      method: 'POST', body: JSON.stringify({ email, password }),
    });
    this.setTokens(res.access_token, res.refresh_token);
    localStorage.setItem('user', JSON.stringify(res.user));
    return res;
  }

  async getMe() {
    return this.request('/api/auth/me');
  }

  logout() {
    this.clearTokens();
    if (typeof window !== 'undefined') window.location.href = '/login';
  }

  // --- Clients ---
  async listClients() { return this.request('/api/clients'); }
  async getClient(id) { return this.request(`/api/clients/${id}`); }
  async createClient(data) {
    return this.request('/api/step-1-onboard', {
      method: 'POST', body: JSON.stringify(data),
    });
  }
  async updateClient(id, data) {
    return this.request(`/api/clients/${id}`, {
      method: 'PATCH', body: JSON.stringify(data),
    });
  }

  // --- Audit (Step 2) ---
  async uploadReport(clientId, file) {
    const formData = new FormData();
    formData.append('report_pdf', file);
    return this.request(`/api/step-2-audit/${clientId}`, {
      method: 'POST', body: formData,
    });
  }
  async listReports(clientId) { return this.request(`/api/clients/${clientId}/reports`); }
  async listItems(clientId) { return this.request(`/api/clients/${clientId}/items`); }
  async clientSummary(clientId) { return this.request(`/api/clients/${clientId}/summary`); }

  // --- Health ---
  async health() { return this.request('/api/health'); }

  // --- Array Credit Monitoring ---
  async arrayEnroll(clientId) {
    return this.request(`/api/array/enroll/${clientId}`, { method: 'POST' });
  }
  async arrayToken(clientId) {
    return this.request(`/api/array/token/${clientId}`, { method: 'POST' });
  }
  async arrayScores(clientId) {
    return this.request(`/api/array/scores/${clientId}`);
  }
  async arrayReport(clientId, bureau = null) {
    const params = bureau ? `?bureau=${bureau}` : '';
    return this.request(`/api/array/report/${clientId}${params}`);
  }
  async arrayAlerts(clientId, since = null, limit = 50) {
    const params = new URLSearchParams({ limit });
    if (since) params.append('since', since);
    return this.request(`/api/array/alerts/${clientId}?${params}`);
  }
  async arrayRefresh(clientId) {
    return this.request(`/api/array/refresh/${clientId}`, { method: 'POST' });
  }
  async arrayKbaQuestions(clientId) {
    return this.request(`/api/array/kba/${clientId}`);
  }
  async arrayKbaSubmit(clientId, sessionId, answers) {
    return this.request(`/api/array/kba/${clientId}`, {
      method: 'POST',
      body: JSON.stringify({ session_id: sessionId, answers }),
    });
  }
  async arrayStatus(clientId) {
    return this.request(`/api/array/status/${clientId}`);
  }

  // --- Experian Credit Monitoring ---
  async experianPull(clientId) {
    return this.request(`/api/experian/pull/${clientId}`, { method: 'POST' });
  }

  // --- Step 3: Formulate ---
  async formulateDispute(clientId) {
    return this.request(`/api/step-3-formulate/${clientId}`, { method: 'POST' });
  }

  // --- Step 4: Dispatch ---
  async dispatchTask(taskId) {
    return this.request(`/api/step-4-dispatch/${taskId}`, { method: 'POST' });
  }

  async getDispatchQueue() {
    return this.request('/api/step-4-dispatch/queue');
  }
}

class ApiError extends Error {
  constructor(status, data) {
    super(data.detail || 'API Error');
    this.status = status;
    this.data = data;
  }
}

export const api = new ApiClient();
export { ApiError };
