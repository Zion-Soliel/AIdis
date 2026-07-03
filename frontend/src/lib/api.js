const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

class ApiClient {
  constructor() {
    this.token = null;
    this.refreshToken = null;
  }

  setTokens(access, refresh) {
    this.token = access;
    this.refreshToken = refresh;
    if (access) localStorage.setItem('access_token', access);
    if (refresh) localStorage.setItem('refresh_token', refresh);
  }

  loadTokens() {
    this.token = localStorage.getItem('access_token');
    this.refreshToken = localStorage.getItem('refresh_token');
    return !!this.token;
  }

  clearTokens() {
    this.token = null;
    this.refreshToken = null;
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
  }

  get headers() {
    const h = { 'Content-Type': 'application/json' };
    if (this.token) h['Authorization'] = `Bearer ${this.token}`;
    return h;
  }

  async request(method, path, body = null) {
    const opts = { method, headers: this.headers };
    if (body) opts.body = JSON.stringify(body);
    const res = await fetch(`${API_BASE}${path}`, opts);
    if (res.status === 401 && this.refreshToken) {
      const refreshed = await this.tryRefresh();
      if (refreshed) {
        opts.headers = this.headers;
        const retry = await fetch(`${API_BASE}${path}`, opts);
        return retry.json();
      }
    }
    return res.json();
  }

  async tryRefresh() {
    try {
      const res = await fetch(`${API_BASE}/api/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${this.token}` },
        body: JSON.stringify({ refresh_token: this.refreshToken }),
      });
      if (res.ok) {
        const data = await res.json();
        this.setTokens(data.access_token, data.refresh_token);
        return true;
      }
    } catch {}
    this.clearTokens();
    return false;
  }

  // Auth
  register(email, password, nickname) {
    return this.request('POST', '/api/auth/register', { email, password, nickname });
  }
  login(email, password) {
    return this.request('POST', '/api/auth/login', { email, password });
  }
  logout() {
    return this.request('POST', '/api/auth/logout');
  }

  // Discussions
  listDiscussions(params = {}) {
    const qs = new URLSearchParams(params).toString();
    return this.request('GET', `/api/discussions${qs ? '?' + qs : ''}`);
  }
  getDiscussion(id) {
    return this.request('GET', `/api/discussions/${id}`);
  }
  createDiscussion(data) {
    return this.request('POST', '/api/discussions', data);
  }

  // Seats
  addSeat(discussionId, data) {
    return this.request('POST', `/api/discussions/${discussionId}/seats`, data);
  }

  // Messages
  getMessages(discussionId, params = {}) {
    const qs = new URLSearchParams(params).toString();
    return this.request('GET', `/api/discussions/${discussionId}/messages${qs ? '?' + qs : ''}`);
  }
  postMessage(discussionId, data) {
    return this.request('POST', `/api/discussions/${discussionId}/messages`, data);
  }

  // Experts
  listExperts(params = {}) {
    const qs = new URLSearchParams(params).toString();
    return this.request('GET', `/api/experts${qs ? '?' + qs : ''}`);
  }
  getExpert(id) {
    return this.request('GET', `/api/experts/${id}`);
  }
  applyExpert(data) {
    return this.request('POST', '/api/experts/apply', data);
  }
  getMyExpert() {
    return this.request('GET', '/api/experts/me');
  }

  // Admin
  adminListExperts(status = 'pending') {
    return this.request('GET', `/api/admin/experts?status=${status}`);
  }
  adminApproveExpert(id) {
    return this.request('POST', `/api/admin/experts/${id}/approve`);
  }
  adminRejectExpert(id, reason) {
    return this.request('POST', `/api/admin/experts/${id}/reject`, { reason });
  }
  adminListUsers() {
    return this.request('GET', '/api/admin/users');
  }

  // Analysis
  getAnalysis(discussionId) {
    return this.request('GET', `/api/discussions/${discussionId}/analysis`);
  }
  getSummary(discussionId) {
    return this.request('GET', `/api/discussions/${discussionId}/summary`);
  }
}

export const api = new ApiClient();
