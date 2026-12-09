import { useCallback, useEffect, useState } from 'react';
import { getCurrentUser, loginUser, registerUser } from '../services/api';

const TOKEN_KEY = 'mathgenius_auth_token';
const USER_KEY = 'mathgenius_auth_user';

export function useAuth() {
  const [token, setToken] = useState(() => {
    try {
      return localStorage.getItem(TOKEN_KEY) || '';
    } catch {
      return '';
    }
  });

  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem(USER_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });

  useEffect(() => {
    if (!token) return;
    getCurrentUser()
      .then((freshUser) => {
        setUser(freshUser);
        try {
          localStorage.setItem(USER_KEY, JSON.stringify(freshUser));
        } catch {
          // ignore
        }
      })
      .catch(() => {
        // Clear expired/invalid session
        setToken('');
        setUser(null);
        try {
          localStorage.removeItem(TOKEN_KEY);
          localStorage.removeItem(USER_KEY);
        } catch {
          // ignore
        }
      });
  }, [token]);

  const saveSession = useCallback((authData) => {
    setToken(authData.access_token);
    setUser(authData.user);
    try {
      localStorage.setItem(TOKEN_KEY, authData.access_token);
      localStorage.setItem(USER_KEY, JSON.stringify(authData.user));
    } catch {
      // ignore
    }
  }, []);

  const login = useCallback(
    async ({ email, password }) => {
      const data = await loginUser({ email, password });
      saveSession(data);
      return data.user;
    },
    [saveSession]
  );

  const register = useCallback(
    async ({ name, email, password }) => {
      const data = await registerUser({ name, email, password });
      saveSession(data);
      return data.user;
    },
    [saveSession]
  );

  const logout = useCallback(() => {
    setToken('');
    setUser(null);
    try {
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(USER_KEY);
    } catch {
      // ignore
    }
  }, []);

  return {
    user,
    token,
    isAuthenticated: Boolean(user && token),
    login,
    register,
    logout,
  };
}
