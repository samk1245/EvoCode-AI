import React, { useState } from 'react';
import { KeyRound, Save, Settings as SettingsIcon, Sparkles, Trash2, User as UserIcon } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import { THEMES, useTheme } from '../contexts/ThemeContext';
import { changePassword, deleteMyAccount } from '../services/api';

interface SettingsPageProps {
  onOpenAuth: () => void;
}

export const SettingsPage: React.FC<SettingsPageProps> = ({ onOpenAuth }) => {
  const { user, updateProfile, logout } = useAuth();
  const { theme, setTheme, reducedMotion, setReducedMotionPref } = useTheme();

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [bio, setBio] = useState(user?.bio || '');
  const [fontSize, setFontSize] = useState(user?.preferences?.fontSize || 13);
  const [showMinimap, setShowMinimap] = useState(user?.preferences?.showMinimap || false);
  const [explanationMode, setExplanationMode] = useState<'beginner' | 'expert'>(
    user?.preferences?.explanationMode || 'expert'
  );
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [passwordMsg, setPasswordMsg] = useState<string | null>(null);
  const [passwordErr, setPasswordErr] = useState<string | null>(null);
  const [deletePassword, setDeletePassword] = useState('');
  const [deleteErr, setDeleteErr] = useState<string | null>(null);

  if (!user) {
    return (
      <div className="rounded-2xl glass-panel p-8 text-center space-y-3 max-w-xl mx-auto mt-8">
        <SettingsIcon className="w-10 h-10 text-cyan-400 mx-auto" />
        <h2 className="text-lg font-bold">Account Settings</h2>
        <p className="text-xs text-slate-500">Sign in to manage your profile, editor preferences, and usage metrics.</p>
        <button type="button" onClick={onOpenAuth} className="px-4 py-2 rounded-xl bg-cyan-500 text-slate-950 font-semibold text-xs">
          Sign In
        </button>
      </div>
    );
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await updateProfile({
        full_name: fullName,
        bio,
        preferences: {
          theme,
          fontSize,
          showMinimap,
          explanationMode,
          reducedMotion,
        },
      });
      setSavedMsg('Profile & preferences saved.');
      setTimeout(() => setSavedMsg(null), 2500);
    } catch (err: any) {
      setSavedMsg(err.message);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <SettingsIcon className="w-5 h-5 text-cyan-400" />
          <span>Account Profile & Workspace Preferences</span>
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Customize typography, Monaco editor ergonomics, theme, motion accessibility, and personal profile.
        </p>
      </div>

      {savedMsg && (
        <div className="px-4 py-2.5 rounded-xl bg-emerald-500/15 border border-emerald-500/35 text-emerald-400 text-xs">
          {savedMsg}
        </div>
      )}

      <form onSubmit={handleSave} className="rounded-2xl glass-panel p-6 space-y-5">
        <div className="flex items-center gap-3 pb-4 border-b border-slate-200 dark:border-slate-800">
          <div className={`w-12 h-12 rounded-2xl bg-gradient-to-tr ${user.avatar_color} flex items-center justify-center text-lg font-bold text-white`}>
            {user.full_name.slice(0, 1).toUpperCase()}
          </div>
          <div>
            <div className="text-sm font-bold text-slate-900 dark:text-white">{user.full_name}</div>
            <div className="text-xs text-slate-500 font-mono">@{user.username} • {user.email} • role:{user.role}</div>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="space-y-1">
            <label className="text-xs font-medium text-slate-600 dark:text-slate-300 flex items-center gap-1.5">
              <UserIcon className="w-3.5 h-3.5 text-cyan-400" />
              <span>Full Name</span>
            </label>
            <input
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs"
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-medium text-slate-600 dark:text-slate-300">Default AI Explanation Level</label>
            <select
              value={explanationMode}
              onChange={(e) => setExplanationMode(e.target.value as 'beginner' | 'expert')}
              className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs"
            >
              <option value="expert">Expert (Complexity & Architecture)</option>
              <option value="beginner">Beginner (Guided Plain-English)</option>
            </select>
          </div>
        </div>

        <div className="space-y-1">
          <label className="text-xs font-medium text-slate-600 dark:text-slate-300">Developer Bio</label>
          <textarea
            rows={2}
            value={bio}
            onChange={(e) => setBio(e.target.value)}
            className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs resize-none"
          />
        </div>

        <div className="space-y-3 pt-2 border-t border-slate-200 dark:border-slate-800">
          <label className="text-xs font-medium text-slate-600 dark:text-slate-300 block">
            Workspace Theme
          </label>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            {THEMES.map((item) => {
              const active = theme === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setTheme(item.id)}
                  className={`p-3 rounded-xl border text-left transition-all ${
                    active
                      ? 'border-sky-500 bg-sky-500/10 ring-1 ring-sky-500/40'
                      : 'border-slate-300/70 dark:border-slate-800 hover:border-slate-400 dark:hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-center gap-1.5 mb-2">
                    {item.swatches.map((hex, i) => (
                      <span
                        key={i}
                        className="w-4 h-4 rounded-full border border-white/20"
                        style={{ backgroundColor: hex }}
                      />
                    ))}
                  </div>
                  <div className="text-xs font-semibold text-slate-900 dark:text-white">{item.name}</div>
                  <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">{item.subtitle}</div>
                </button>
              );
            })}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2 border-t border-slate-200 dark:border-slate-800">
          <div className="space-y-1">
            <label className="text-xs font-medium">Editor Font Size ({fontSize}px)</label>
            <input
              type="range"
              min={11}
              max={18}
              value={fontSize}
              onChange={(e) => setFontSize(Number(e.target.value))}
              className="w-full accent-sky-500 mt-2"
            />
          </div>

          <div className="space-y-2 pt-1 text-xs">
            <label className="flex items-center gap-2 cursor-pointer">
              <input type="checkbox" checked={showMinimap} onChange={(e) => setShowMinimap(e.target.checked)} className="accent-sky-500" />
              <span>Monaco Minimap</span>
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input type="checkbox" checked={reducedMotion} onChange={(e) => setReducedMotionPref(e.target.checked)} className="accent-sky-500" />
              <span>Reduced Motion</span>
            </label>
          </div>
        </div>

        <div className="flex items-center justify-between pt-2">
          <div className="text-[11px] font-mono text-slate-500 flex items-center gap-2">
            <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
            <span>Usage: {user.ai_requests_count} AI calls • {user.executions_count} sandbox runs • ~{user.tokens_estimated} tokens</span>
          </div>
          <button
            type="submit"
            className="px-4 py-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 text-white font-semibold text-xs flex items-center gap-1.5"
          >
            <Save className="w-3.5 h-3.5" />
            <span>Save Changes</span>
          </button>
        </div>
      </form>

      {/* Change Password */}
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          setPasswordMsg(null);
          setPasswordErr(null);
          try {
            const res = await changePassword({
              current_password: currentPassword,
              new_password: newPassword,
            });
            setPasswordMsg(res.message);
            setCurrentPassword('');
            setNewPassword('');
          } catch (err: any) {
            setPasswordErr(err.message || 'Failed to update password');
          }
        }}
        className="rounded-2xl glass-panel p-6 space-y-4"
      >
        <div className="flex items-center gap-2">
          <KeyRound className="w-4 h-4 text-cyan-400" />
          <h2 className="text-sm font-bold text-slate-900 dark:text-white">Security & Password</h2>
        </div>
        {passwordMsg && (
          <div className="px-3 py-2 rounded-xl bg-emerald-500/15 border border-emerald-500/35 text-emerald-400 text-xs">
            {passwordMsg}
          </div>
        )}
        {passwordErr && (
          <div className="px-3 py-2 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs">
            {passwordErr}
          </div>
        )}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="space-y-1">
            <label className="text-xs font-medium text-slate-600 dark:text-slate-300">Current Password</label>
            <input
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs"
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-medium text-slate-600 dark:text-slate-300">New Password</label>
            <input
              type="password"
              required
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              placeholder="Minimum 8 characters"
              className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs"
            />
          </div>
        </div>
        <div className="flex justify-end">
          <button
            type="submit"
            className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-white font-semibold text-xs border border-slate-700"
          >
            Update Password
          </button>
        </div>
      </form>

      {/* Danger Zone: Delete Account */}
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          setDeleteErr(null);
          try {
            await deleteMyAccount(deletePassword);
            logout();
          } catch (err: any) {
            setDeleteErr(err.message || 'Failed to delete account');
          }
        }}
        className="rounded-2xl glass-panel border border-rose-500/30 p-6 space-y-4"
      >
        <div className="flex items-center gap-2 text-rose-400">
          <Trash2 className="w-4 h-4" />
          <h2 className="text-sm font-bold">Danger Zone — Delete Account</h2>
        </div>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Permanently delete your account, workspaces, projects, snippets, and AI conversations. This cannot be undone.
        </p>
        {deleteErr && (
          <div className="px-3 py-2 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs">
            {deleteErr}
          </div>
        )}
        <div className="flex flex-col sm:flex-row gap-3 sm:items-center">
          <input
            type="password"
            required
            value={deletePassword}
            onChange={(e) => setDeletePassword(e.target.value)}
            placeholder="Confirm with your current password"
            className="flex-1 px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-rose-500/30 text-xs"
          />
          <button
            type="submit"
            className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-white font-semibold text-xs"
          >
            Delete Account
          </button>
        </div>
      </form>
    </div>
  );
};
