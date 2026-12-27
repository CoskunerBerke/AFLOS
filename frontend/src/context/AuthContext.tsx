import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import type { CurrentUser } from '../types/api';
import {
  apiClient,
  type BackendConnectionMode,
  type CitizenRegisterInput,
} from '../services/apiClient';
import { DEMO_PASSWORD } from '../data/mockSeedData';

interface AuthContextValue {
  user: CurrentUser | null;
  connectionMode: BackendConnectionMode;
  loading: boolean;
  login: (email: string, password: string) => Promise<CurrentUser>;
  quickDemoLogin: (email: string) => Promise<CurrentUser>;
  registerCitizen: (payload: CitizenRegisterInput) => Promise<CurrentUser>;
  logout: () => void;
  refreshHealth: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<CurrentUser | null>(null);
  const [connectionMode, setConnectionMode] = useState<BackendConnectionMode>('demo');
  const [loading, setLoading] = useState(true);

  const refreshHealth = useCallback(async () => {
    const mode = await apiClient.checkHealth();
    setConnectionMode(mode);
  }, []);

  useEffect(() => {
    const unsubscribe = apiClient.subscribeMode(setConnectionMode);
    let mounted = true;
    void (async () => {
      await refreshHealth();
      const existing = await apiClient.getCurrentUser();
      if (mounted) {
        setUser(existing);
        setLoading(false);
      }
    })();
    return () => {
      mounted = false;
      unsubscribe();
    };
  }, [refreshHealth]);

  const login = useCallback(async (email: string, password: string) => {
    const res = await apiClient.login({ email, password });
    setUser(res.user);
    return res.user;
  }, []);

  const quickDemoLogin = useCallback(async (email: string) => {
    const res = await apiClient.login({ email, password: DEMO_PASSWORD });
    setUser(res.user);
    return res.user;
  }, []);

  const registerCitizen = useCallback(async (payload: CitizenRegisterInput) => {
    const res = await apiClient.registerCitizen(payload);
    setUser(res.user);
    return res.user;
  }, []);

  const logout = useCallback(() => {
    apiClient.setAccessToken(null);
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        connectionMode,
        loading,
        login,
        quickDemoLogin,
        registerCitizen,
        logout,
        refreshHealth,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
