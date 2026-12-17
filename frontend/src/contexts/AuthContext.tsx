import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { User, UserPreferences } from '../types';
import {
  fetchMe,
  getStoredToken,
  loginAccount,
  registerAccount,
  setStoredToken,
  updateMyProfile,
} from '../services/api';
import { useTheme } from './ThemeContext';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  unreadNotifications: number;
  pendingInvites: number;
  login: (emailOrUsername: string, password: string) => Promise<void>;
  register: (email: string, username: string, fullName: string, password: string) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
  updateProfile: (patch: Omit<Partial<User>, 'preferences'> & { preferences?: Partial<UserPreferences> }) => Promise<User>;
}

const AuthContext = createContext<AuthContextValue>({
  user: null,
  loading: true,
  unreadNotifications: 0,
  pendingInvites: 0,
  login: async () => {},
  register: async () => {},
  logout: () => {},
  refreshUser: async () => {},
  updateProfile: async () => {
    throw new Error('Not initialized');
  },
});

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [unreadNotifications, setUnreadNotifications] = useState(0);
  const [pendingInvites, setPendingInvites] = useState(0);
  const { setTheme, setReducedMotionPref } = useTheme();

  const applyPrefs = useCallback(
    (u: User) => {
      if (u.preferences?.theme) setTheme(u.preferences.theme);
      if (typeof u.preferences?.reducedMotion === 'boolean') {
        setReducedMotionPref(u.preferences.reducedMotion);
      }
    },
    [setTheme, setReducedMotionPref]
  );

  const refreshUser = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const data = await fetchMe();
      setUser(data.user);
      setUnreadNotifications(data.unread_notifications);
      setPendingInvites(data.pending_invites);
      applyPrefs(data.user);
    } catch {
      setStoredToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const login = async (emailOrUsername: string, password: string) => {
    const res = await loginAccount({ email_or_username: emailOrUsername, password });
    setStoredToken(res.access_token);
    setUser(res.user);
    applyPrefs(res.user);
    await refreshUser();
  };

  const register = async (email: string, username: string, fullName: string, password: string) => {
    const res = await registerAccount({ email, username, full_name: fullName, password });
    setStoredToken(res.access_token);
    setUser(res.user);
    await refreshUser();
  };

  const logout = () => {
    setStoredToken(null);
    setUser(null);
    setUnreadNotifications(0);
    setPendingInvites(0);
  };

  const updateProfile = async (patch: Omit<Partial<User>, 'preferences'> & { preferences?: Partial<UserPreferences> }) => {
    const updated = await updateMyProfile(patch);
    setUser(updated);
    applyPrefs(updated);
    return updated;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        unreadNotifications,
        pendingInvites,
        login,
        register,
        logout,
        refreshUser,
        updateProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
