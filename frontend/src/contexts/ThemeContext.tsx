import React, { createContext, useContext, useEffect, useState } from 'react';
import { ThemeId } from '../types';

export interface ThemeMeta {
  id: ThemeId;
  name: string;
  subtitle: string;
  isDark: boolean;
  swatches: [string, string, string];
}

export const THEMES: ThemeMeta[] = [
  {
    id: 'midnight-graphite',
    name: 'Midnight Graphite',
    subtitle: 'Deep charcoal, muted blue & subtle cyan',
    isDark: true,
    swatches: ['#0b0f14', '#1e293b', '#38bdf8'],
  },
  {
    id: 'arctic-light',
    name: 'Arctic Light',
    subtitle: 'Off-white, slate grey & refined blue',
    isDark: false,
    swatches: ['#f6f8fb', '#e2e8f0', '#2563eb'],
  },
  {
    id: 'forest-studio',
    name: 'Forest Studio',
    subtitle: 'Deep forest green, soft mint & warm neutrals',
    isDark: true,
    swatches: ['#050d09', '#0f271c', '#34d399'],
  },
];

export function normalizeTheme(raw?: string | null): ThemeId {
  if (raw === 'arctic-light' || raw === 'light') return 'arctic-light';
  if (raw === 'forest-studio') return 'forest-studio';
  return 'midnight-graphite';
}

interface ThemeContextValue {
  theme: ThemeId;
  isDark: boolean;
  toggleTheme: () => void;
  setTheme: (t: ThemeId | string) => void;
  reducedMotion: boolean;
  setReducedMotionPref: (val: boolean) => void;
}

const ThemeContext = createContext<ThemeContextValue>({
  theme: 'midnight-graphite',
  isDark: true,
  toggleTheme: () => {},
  setTheme: () => {},
  reducedMotion: false,
  setReducedMotionPref: () => {},
});

export const ThemeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [theme, setThemeState] = useState<ThemeId>(() => {
    const saved = localStorage.getItem('evocode_theme');
    return normalizeTheme(saved);
  });

  const [systemReduced, setSystemReduced] = useState<boolean>(() => {
    if (typeof window === 'undefined' || !window.matchMedia) return false;
    return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  });
  const [userReduced, setUserReduced] = useState<boolean>(
    () => localStorage.getItem('evocode_reduced_motion') === 'true'
  );

  const isDark = theme !== 'arctic-light';

  useEffect(() => {
    const root = document.documentElement;
    root.setAttribute('data-theme', theme);
    if (isDark) root.classList.add('dark');
    else root.classList.remove('dark');
    localStorage.setItem('evocode_theme', theme);
  }, [theme, isDark]);

  useEffect(() => {
    if (!window.matchMedia) return;
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)');
    const listener = (e: MediaQueryListEvent) => setSystemReduced(e.matches);
    mq.addEventListener('change', listener);
    return () => mq.removeEventListener('change', listener);
  }, []);

  const setTheme = (t: ThemeId | string) => setThemeState(normalizeTheme(t));
  const toggleTheme = () => {
    const order: ThemeId[] = ['midnight-graphite', 'arctic-light', 'forest-studio'];
    setThemeState((prev) => order[(order.indexOf(prev) + 1) % order.length]);
  };
  const setReducedMotionPref = (val: boolean) => {
    setUserReduced(val);
    localStorage.setItem('evocode_reduced_motion', String(val));
  };

  return (
    <ThemeContext.Provider
      value={{
        theme,
        isDark,
        toggleTheme,
        setTheme,
        reducedMotion: systemReduced || userReduced,
        setReducedMotionPref,
      }}
    >
      {children}
    </ThemeContext.Provider>
  );
};

export const useTheme = () => useContext(ThemeContext);
