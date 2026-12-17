import React, { useEffect, useRef, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import {
  Activity,
  Bell,
  Bot,
  Check,
  LogIn,
  LogOut,
  Menu,
  Palette,
  Search,
  Settings,
  Shield,
  User as UserIcon,
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import { THEMES, useTheme } from '../contexts/ThemeContext';
import {
  fetchNotifications,
  markAllNotificationsRead,
  markNotificationRead,
} from '../services/api';
import { AIStatus, NotificationItem } from '../types';

interface HeaderProps {
  backendOnline: boolean;
  aiStatus: AIStatus | null;
  activeRunCount: number;
  onNavigate: (tab: string) => void;
  onOpenMobileNav: () => void;
  onOpenAuth: () => void;
}

const SEARCH_COMMANDS = [
  { id: 'dashboard', label: 'Dashboard Overview', category: 'Workspace' },
  { id: 'studio', label: 'AI Code Studio (Generate, Debug, Review, Security)', category: 'AI' },
  { id: 'projects', label: 'AI Project Builder (Starter Stacks & Schemas)', category: 'Builder' },
  { id: 'devtools', label: 'DevTools Hub (GitHub, SQL, Regex, JSON, API Docs, Git, DSA)', category: 'Tools' },
  { id: 'workflow3d', label: '3D Holographic Pipeline Studio', category: 'Evolution' },
  { id: 'lab', label: 'Algorithm Optimization Lab', category: 'Evolution' },
  { id: 'runs', label: 'Optimization Runs & Candidates', category: 'Evolution' },
  { id: 'compare', label: 'Candidate Diff Matrix', category: 'Evolution' },
  { id: 'benchmarks', label: 'Empirical Benchmark Explorer', category: 'Evolution' },
  { id: 'library', label: 'Algorithm Catalog & Library', category: 'Evolution' },
  { id: 'workspaces', label: 'Team Workspaces & Invitations', category: 'Collaboration' },
  { id: 'settings', label: 'Account Settings & Preferences', category: 'Account' },
  { id: 'docs', label: 'Architecture & Security Documentation', category: 'Docs' },
];

export const Header: React.FC<HeaderProps> = ({
  backendOnline,
  aiStatus,
  activeRunCount,
  onNavigate,
  onOpenMobileNav,
  onOpenAuth,
}) => {
  const { user, unreadNotifications, logout, refreshUser, updateProfile } = useAuth();
  const { theme, setTheme } = useTheme();

  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [themeOpen, setThemeOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [profileOpen, setProfileOpen] = useState(false);

  const themeRef = useRef<HTMLDivElement>(null);
  const notifRef = useRef<HTMLDivElement>(null);
  const profileRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setSearchOpen((prev) => !prev);
      }
      if (e.key === 'Escape') {
        setSearchOpen(false);
        setThemeOpen(false);
        setNotifOpen(false);
        setProfileOpen(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  useEffect(() => {
    const onOutside = (e: MouseEvent) => {
      if (themeRef.current && !themeRef.current.contains(e.target as Node)) setThemeOpen(false);
      if (notifRef.current && !notifRef.current.contains(e.target as Node)) setNotifOpen(false);
      if (profileRef.current && !profileRef.current.contains(e.target as Node)) setProfileOpen(false);
    };
    document.addEventListener('mousedown', onOutside);
    return () => document.removeEventListener('mousedown', onOutside);
  }, []);

  const handleSelectTheme = (nextTheme: string) => {
    setTheme(nextTheme);
    setThemeOpen(false);
    if (user) {
      updateProfile({ preferences: { theme: nextTheme as any } }).catch(() => {});
    }
  };

  const openNotifications = async () => {
    setNotifOpen((prev) => !prev);
    if (user && !notifOpen) {
      try {
        const list = await fetchNotifications();
        setNotifications(list);
      } catch {
        // ignore
      }
    }
  };

  const handleReadNotif = async (n: NotificationItem) => {
    try {
      await markNotificationRead(n.id);
      setNotifications((prev) => prev.map((x) => (x.id === n.id ? { ...x, is_read: true } : x)));
      await refreshUser();
    } catch {
      // ignore
    }
    setNotifOpen(false);
    if (n.link_tab) onNavigate(n.link_tab);
  };

  const handleReadAll = async () => {
    try {
      await markAllNotificationsRead();
      setNotifications((prev) => prev.map((x) => ({ ...x, is_read: true })));
      await refreshUser();
    } catch {
      // ignore
    }
  };

  const filteredCommands = SEARCH_COMMANDS.filter(
    (c) =>
      c.label.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.category.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <>
      <header className="h-16 border-b border-slate-200/80 dark:border-slate-800/80 glass-panel px-4 sm:px-6 flex items-center justify-between gap-3 shrink-0 z-20">
        {/* Left: Mobile Menu + Command Search */}
        <div className="flex items-center gap-3 min-w-0">
          <button
            type="button"
            onClick={onOpenMobileNav}
            aria-label="Open navigation menu"
            className="md:hidden p-2 rounded-xl border border-slate-300 dark:border-slate-800 text-slate-600 dark:text-slate-300"
          >
            <Menu className="w-4 h-4" />
          </button>

          <button
            type="button"
            onClick={() => setSearchOpen(true)}
            className="flex items-center gap-2.5 px-3 py-1.5 rounded-xl bg-emerald-50/70 dark:bg-[#07130d] border border-emerald-500/20 dark:border-emerald-900/70 hover:border-emerald-500/50 text-xs text-slate-600 dark:text-slate-300 w-44 sm:w-64 md:w-72 justify-between transition-colors"
          >
            <span className="flex items-center gap-2 truncate">
              <Search className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
              <span className="truncate">Search tools, studio, labs...</span>
            </span>
            <kbd className="hidden sm:inline-block px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 font-mono text-[10px]">
              Ctrl K
            </kbd>
          </button>

          {/* AI Engine Readiness Badge */}
          <div className="hidden xl:flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/25 text-[11px] font-mono">
            <Bot className={`w-3.5 h-3.5 ${aiStatus?.live_llm_ready ? 'text-emerald-400' : 'text-emerald-600 dark:text-emerald-400'}`} />
            <span className="text-emerald-800 dark:text-emerald-200">
              {aiStatus?.live_llm_ready ? `LLM: ${aiStatus.provider}` : 'AST + Multi-Lang Engine'}
            </span>
          </div>
        </div>

        {/* Right Controls */}
        <div className="flex items-center gap-2 sm:gap-2.5">
          {activeRunCount > 0 && (
            <div className="hidden sm:flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-amber-500/10 border border-amber-500/30 text-amber-500 dark:text-amber-300 text-xs font-mono">
              <Activity className="w-3.5 h-3.5 animate-spin" />
              <span>{activeRunCount} Active</span>
            </div>
          )}

          {/* Backend Status */}
          <div className="hidden sm:flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-900/80 border border-slate-300/60 dark:border-slate-800 text-[11px] font-mono">
            <span
              className={`w-2 h-2 rounded-full ${
                backendOnline ? 'bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.7)]' : 'bg-rose-400'
              }`}
            />
            <span className="text-slate-600 dark:text-slate-300">{backendOnline ? 'ONLINE' : 'OFFLINE'}</span>
          </div>

          {/* Theme Switcher */}
          <div className="relative" ref={themeRef}>
            <button
              type="button"
              onClick={() => setThemeOpen((prev) => !prev)}
              aria-label="Switch theme"
              title="Switch workspace theme"
              className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl theme-subtle text-slate-600 dark:text-slate-300 hover:border-sky-500/40 transition-colors text-xs"
            >
              <Palette className="w-3.5 h-3.5" style={{ color: 'var(--accent-primary)' }} />
              <span className="hidden md:inline font-medium">
                {THEMES.find((t) => t.id === theme)?.name || 'Theme'}
              </span>
            </button>

            <AnimatePresence>
              {themeOpen && (
                <motion.div
                  initial={{ opacity: 0, y: 8, scale: 0.97 }}
                  animate={{ opacity: 1, y: 0, scale: 1 }}
                  exit={{ opacity: 0, y: 6, scale: 0.97 }}
                  transition={{ duration: 0.14 }}
                  className="absolute right-0 mt-2 w-64 rounded-2xl glass-panel shadow-2xl overflow-hidden z-40 p-1.5 space-y-1"
                >
                  <div className="px-2.5 py-1.5 text-[10px] font-mono uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    Workspace Theme
                  </div>
                  {THEMES.map((item) => {
                    const active = item.id === theme;
                    return (
                      <button
                        key={item.id}
                        type="button"
                        onClick={() => handleSelectTheme(item.id)}
                        className={`w-full flex items-center justify-between gap-2.5 px-2.5 py-2 rounded-xl text-left transition-colors ${
                          active
                            ? 'bg-slate-200/70 dark:bg-slate-800/80'
                            : 'hover:bg-slate-200/40 dark:hover:bg-slate-800/40'
                        }`}
                      >
                        <div className="flex items-center gap-2.5 min-w-0">
                          <div className="flex -space-x-1 shrink-0">
                            {item.swatches.map((hex, i) => (
                              <span
                                key={i}
                                className="w-3.5 h-3.5 rounded-full border border-white/25"
                                style={{ backgroundColor: hex }}
                              />
                            ))}
                          </div>
                          <div className="min-w-0">
                            <div className="text-xs font-semibold text-slate-900 dark:text-slate-100 truncate">
                              {item.name}
                            </div>
                            <div className="text-[10px] text-slate-500 dark:text-slate-400 truncate">
                              {item.subtitle}
                            </div>
                          </div>
                        </div>
                        {active && <Check className="w-3.5 h-3.5 shrink-0" style={{ color: 'var(--accent-primary)' }} />}
                      </button>
                    );
                  })}
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {/* Notification Center */}
          {user && (
            <div className="relative" ref={notifRef}>
              <button
                type="button"
                onClick={openNotifications}
                aria-label="Notifications"
                className="relative p-2 rounded-xl bg-slate-100 dark:bg-slate-900/80 border border-slate-300/60 dark:border-slate-800 text-slate-600 dark:text-slate-300 hover:border-cyan-500/40 transition-colors"
              >
                <Bell className="w-4 h-4" />
                {unreadNotifications > 0 && (
                  <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-cyan-500 text-slate-950 font-mono text-[10px] font-bold flex items-center justify-center">
                    {unreadNotifications > 9 ? '9+' : unreadNotifications}
                  </span>
                )}
              </button>

              <AnimatePresence>
                {notifOpen && (
                  <motion.div
                    initial={{ opacity: 0, y: 8, scale: 0.97 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: 6, scale: 0.97 }}
                    className="absolute right-0 mt-2 w-80 max-w-[90vw] rounded-2xl glass-panel border border-slate-300/70 dark:border-slate-800 shadow-2xl overflow-hidden z-40"
                  >
                    <div className="px-4 py-3 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
                      <span className="text-xs font-bold text-slate-900 dark:text-white">Notification Center</span>
                      <button
                        type="button"
                        onClick={handleReadAll}
                        className="text-[11px] text-cyan-600 dark:text-cyan-400 hover:underline"
                      >
                        Mark all read
                      </button>
                    </div>
                    <div className="max-h-72 overflow-y-auto divide-y divide-slate-200/70 dark:divide-slate-800/70">
                      {notifications.length === 0 ? (
                        <div className="p-5 text-center text-xs text-slate-500">All caught up.</div>
                      ) : (
                        notifications.map((n) => (
                          <button
                            key={n.id}
                            type="button"
                            onClick={() => handleReadNotif(n)}
                            className={`w-full text-left p-3.5 hover:bg-slate-200/50 dark:hover:bg-slate-800/40 transition-colors ${
                              !n.is_read ? 'bg-cyan-500/5' : ''
                            }`}
                          >
                            <div className="flex items-center justify-between gap-2">
                              <span className="text-xs font-semibold text-slate-800 dark:text-slate-100">{n.title}</span>
                              {!n.is_read && <span className="w-2 h-2 rounded-full bg-cyan-400 shrink-0" />}
                            </div>
                            <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5 line-clamp-2">{n.message}</p>
                          </button>
                        ))
                      )}
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          )}

          {/* Profile Menu or Sign In */}
          {user ? (
            <div className="relative" ref={profileRef}>
              <button
                type="button"
                onClick={() => setProfileOpen((p) => !p)}
                className="flex items-center gap-2 pl-1.5 pr-2.5 py-1 rounded-xl bg-slate-100 dark:bg-slate-900/80 border border-slate-300/60 dark:border-slate-800 hover:border-cyan-500/40 transition-colors"
              >
                <div className={`w-6 h-6 rounded-lg bg-gradient-to-tr ${user.avatar_color} flex items-center justify-center text-[11px] font-bold text-white`}>
                  {user.full_name.slice(0, 1).toUpperCase()}
                </div>
                <span className="hidden sm:inline text-xs font-medium text-slate-800 dark:text-slate-200 max-w-[100px] truncate">
                  {user.username}
                </span>
              </button>

              <AnimatePresence>
                {profileOpen && (
                  <motion.div
                    initial={{ opacity: 0, y: 8, scale: 0.97 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: 6, scale: 0.97 }}
                    className="absolute right-0 mt-2 w-60 rounded-2xl glass-panel border border-slate-300/70 dark:border-slate-800 shadow-2xl overflow-hidden z-40"
                  >
                    <div className="p-3.5 border-b border-slate-200 dark:border-slate-800">
                      <div className="text-xs font-bold text-slate-900 dark:text-white">{user.full_name}</div>
                      <div className="text-[11px] text-slate-500 truncate">{user.email}</div>
                      <span className="inline-flex items-center gap-1 mt-1.5 px-2 py-0.5 rounded-full bg-cyan-500/10 border border-cyan-500/30 text-cyan-600 dark:text-cyan-300 text-[10px] font-mono uppercase">
                        {user.role === 'admin' ? <Shield className="w-3 h-3" /> : <UserIcon className="w-3 h-3" />}
                        {user.role}
                      </span>
                    </div>
                    <div className="p-1.5 space-y-0.5 text-xs">
                      <button
                        type="button"
                        onClick={() => { setProfileOpen(false); onNavigate('settings'); }}
                        className="w-full flex items-center gap-2 px-3 py-2 rounded-xl hover:bg-slate-200/60 dark:hover:bg-slate-800/60 text-slate-700 dark:text-slate-200"
                      >
                        <Settings className="w-3.5 h-3.5" />
                        <span>Account & Preferences</span>
                      </button>
                      {user.role === 'admin' && (
                        <button
                          type="button"
                          onClick={() => { setProfileOpen(false); onNavigate('admin'); }}
                          className="w-full flex items-center gap-2 px-3 py-2 rounded-xl hover:bg-slate-200/60 dark:hover:bg-slate-800/60 text-violet-600 dark:text-violet-300"
                        >
                          <Shield className="w-3.5 h-3.5" />
                          <span>Admin Console</span>
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => { setProfileOpen(false); logout(); }}
                        className="w-full flex items-center gap-2 px-3 py-2 rounded-xl hover:bg-rose-500/10 text-rose-500"
                      >
                        <LogOut className="w-3.5 h-3.5" />
                        <span>Sign Out</span>
                      </button>
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          ) : (
            <button
              type="button"
              onClick={onOpenAuth}
              className="px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-emerald-700 to-emerald-500 hover:from-emerald-600 hover:to-emerald-400 text-white text-xs font-semibold flex items-center gap-1.5 shadow-sm shadow-emerald-600/20"
            >
              <LogIn className="w-3.5 h-3.5" />
              <span>Sign In</span>
            </button>
          )}
        </div>
      </header>

      {/* Command Search Palette Modal */}
      <AnimatePresence>
        {searchOpen && (
          <div
            onClick={() => setSearchOpen(false)}
            className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-start justify-center pt-20 p-4"
          >
            <motion.div
              initial={{ opacity: 0, y: -12, scale: 0.98 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: -8, scale: 0.98 }}
              onClick={(e) => e.stopPropagation()}
              className="w-full max-w-lg rounded-2xl glass-panel border border-cyan-500/30 shadow-2xl overflow-hidden"
            >
              <div className="flex items-center gap-2.5 px-4 py-3 border-b border-slate-200 dark:border-slate-800">
                <Search className="w-4 h-4 text-cyan-400" />
                <input
                  autoFocus
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Jump to AI Studio, Project Builder, SQL, Algorithm Lab..."
                  className="flex-1 bg-transparent text-xs text-slate-900 dark:text-white focus:outline-none"
                />
                <kbd className="px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-800 text-[10px] font-mono text-slate-400">
                  ESC
                </kbd>
              </div>
              <div className="max-h-72 overflow-y-auto p-2 space-y-1">
                {filteredCommands.map((cmd) => (
                  <button
                    key={cmd.id}
                    type="button"
                    onClick={() => {
                      onNavigate(cmd.id);
                      setSearchOpen(false);
                      setSearchQuery('');
                    }}
                    className="w-full flex items-center justify-between px-3 py-2.5 rounded-xl hover:bg-cyan-500/10 text-left transition-colors"
                  >
                    <span className="text-xs font-medium text-slate-800 dark:text-slate-100">{cmd.label}</span>
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-200 dark:bg-slate-800 text-slate-500 dark:text-slate-400">
                      {cmd.category}
                    </span>
                  </button>
                ))}
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </>
  );
};
