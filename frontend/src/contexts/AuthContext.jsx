import { createContext, useContext, useState, useEffect } from 'react';
import { api } from '../lib/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const hasToken = api.loadTokens();
    if (hasToken) {
      try {
        const payload = JSON.parse(atob(api.token.split('.')[1]));
        setUser({ id: payload.sub, role: payload.role });
      } catch {
        api.clearTokens();
      }
    }
    setLoading(false);
  }, []);

  const login = async (email, password) => {
    const data = await api.login(email, password);
    if (data.access_token) {
      api.setTokens(data.access_token, data.refresh_token);
      const payload = JSON.parse(atob(api.token.split('.')[1]));
      setUser({ id: payload.sub, role: payload.role, email: payload.email });
      return { success: true };
    }
    return { success: false, error: data.error?.message || 'Login failed' };
  };

  const register = async (email, password, nickname) => {
    const data = await api.register(email, password, nickname);
    if (data.id || data.user_id) return { success: true };
    return { success: false, error: data.error?.message || 'Registration failed' };
  };

  const logout = async () => {
    await api.logout();
    api.clearTokens();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
