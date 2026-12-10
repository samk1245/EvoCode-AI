import React, { useEffect, useState } from 'react';
import {
  Activity,
  Check,
  FolderGit2,
  MailPlus,
  MessageSquare,
  Plus,
  Users,
  X,
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import {
  createWorkspace,
  fetchWorkspaceDetail,
  fetchWorkspaces,
  inviteWorkspaceMember,
  respondWorkspaceInvite,
} from '../services/api';
import { WorkspaceDetail, WorkspaceSummary } from '../types';

interface WorkspacesPageProps {
  onOpenAuth: () => void;
  onNavigate: (tab: string) => void;
}

export const WorkspacesPage: React.FC<WorkspacesPageProps> = ({ onOpenAuth, onNavigate }) => {
  const { user, refreshUser } = useAuth();
  const [workspaces, setWorkspaces] = useState<WorkspaceSummary[]>([]);
  const [invites, setInvites] = useState<Array<Record<string, any>>>([]);
  const [selectedWs, setSelectedWs] = useState<WorkspaceDetail | null>(null);

  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState('editor');
  const [msg, setMsg] = useState<string | null>(null);

  const loadData = async () => {
    if (!user) return;
    try {
      const res = await fetchWorkspaces();
      setWorkspaces(res.workspaces);
      setInvites(res.pending_invites);
      if (res.workspaces.length > 0) {
        const detail = await fetchWorkspaceDetail(res.workspaces[0].id);
        setSelectedWs(detail);
      }
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadData();
  }, [user]);

  if (!user) {
    return (
      <div className="rounded-2xl glass-panel p-8 text-center space-y-3 max-w-xl mx-auto mt-8">
        <Users className="w-10 h-10 text-cyan-400 mx-auto" />
        <h2 className="text-lg font-bold text-slate-900 dark:text-white">Team Workspaces</h2>
        <p className="text-xs text-slate-500">
          Sign in to collaborate with teammates on shared projects, optimization runs, and AI Studio conversations.
        </p>
        <button
          type="button"
          onClick={onOpenAuth}
          className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-violet-600 text-white text-xs font-semibold"
        >
          Sign In
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <Users className="w-5 h-5 text-cyan-400" />
          <span>Team Workspaces & Collaboration</span>
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Role-controlled team spaces with shared projects, AI conversations, invitations, and live activity feeds.
        </p>
      </div>

      {msg && (
        <div className="px-4 py-2.5 rounded-xl bg-cyan-500/10 border border-cyan-500/30 text-cyan-500 text-xs">
          {msg}
        </div>
      )}

      {/* Pending Invitations */}
      {invites.length > 0 && (
        <div className="rounded-2xl glass-panel p-4 border border-violet-500/35 space-y-2.5">
          <div className="text-xs font-bold text-violet-400">Pending Workspace Invitations</div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {invites.map((inv) => (
              <div key={inv.id} className="p-3 rounded-xl bg-slate-100/80 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-2 text-xs">
                <div>
                  <div className="font-bold text-slate-900 dark:text-white">{inv.workspace_name}</div>
                  <div className="text-[11px] text-slate-500">Invited by {inv.invited_by} as {inv.role}</div>
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={async () => {
                      await respondWorkspaceInvite(inv.id, true);
                      await loadData();
                      await refreshUser();
                    }}
                    className="p-1.5 rounded-lg bg-emerald-500 text-slate-950"
                  >
                    <Check className="w-3.5 h-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      await respondWorkspaceInvite(inv.id, false);
                      await loadData();
                      await refreshUser();
                    }}
                    className="p-1.5 rounded-lg bg-rose-500/20 text-rose-400"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Left: Workspace List + Create */}
        <div className="xl:col-span-4 space-y-4">
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              try {
                const ws = await createWorkspace({ name: newName, description: newDesc });
                setWorkspaces((prev) => [ws, ...prev]);
                setSelectedWs(await fetchWorkspaceDetail(ws.id));
                setNewName('');
                setNewDesc('');
              } catch (err: any) {
                setMsg(err.message);
              }
            }}
            className="rounded-2xl glass-panel p-4 space-y-3"
          >
            <div className="text-xs font-bold text-slate-900 dark:text-white">Create Team Workspace</div>
            <input
              required
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="Workspace name..."
              className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs"
            />
            <input
              value={newDesc}
              onChange={(e) => setNewDesc(e.target.value)}
              placeholder="Short purpose..."
              className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs"
            />
            <button
              type="submit"
              className="w-full py-2 rounded-xl bg-cyan-500 text-slate-950 font-semibold text-xs flex items-center justify-center gap-1.5"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Create Workspace</span>
            </button>
          </form>

          <div className="rounded-2xl glass-panel p-4 space-y-2">
            <div className="text-xs font-bold text-slate-900 dark:text-white">Your Workspaces ({workspaces.length})</div>
            {workspaces.map((ws) => (
              <button
                key={ws.id}
                type="button"
                onClick={async () => setSelectedWs(await fetchWorkspaceDetail(ws.id))}
                className={`w-full text-left p-3 rounded-xl border transition-colors ${
                  selectedWs?.id === ws.id
                    ? 'bg-cyan-500/10 border-cyan-500/45'
                    : 'bg-slate-100/70 dark:bg-slate-950/60 border-slate-200 dark:border-slate-800'
                }`}
              >
                <div className="flex items-center justify-between text-xs">
                  <span className="font-bold text-slate-900 dark:text-white">{ws.name}</span>
                  <span className="font-mono text-[10px] uppercase text-cyan-400">{ws.my_role}</span>
                </div>
                <div className="text-[11px] text-slate-500 mt-0.5">{ws.member_count} member(s)</div>
              </button>
            ))}
          </div>
        </div>

        {/* Right: Workspace Detail */}
        <div className="xl:col-span-8">
          {selectedWs ? (
            <div className="rounded-2xl glass-panel p-5 space-y-5">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-200 dark:border-slate-800 pb-3">
                <div>
                  <h2 className="text-base font-bold text-slate-900 dark:text-white">{selectedWs.name}</h2>
                  <p className="text-xs text-slate-500">{selectedWs.description}</p>
                </div>
                {['owner', 'editor'].includes(selectedWs.my_role) && (
                  <form
                    onSubmit={async (e) => {
                      e.preventDefault();
                      try {
                        await inviteWorkspaceMember(selectedWs.id, { email: inviteEmail, role: inviteRole });
                        setInviteEmail('');
                        setSelectedWs(await fetchWorkspaceDetail(selectedWs.id));
                        setMsg('Invitation sent!');
                      } catch (err: any) {
                        setMsg(err.message);
                      }
                    }}
                    className="flex items-center gap-2"
                  >
                    <input
                      type="email"
                      required
                      value={inviteEmail}
                      onChange={(e) => setInviteEmail(e.target.value)}
                      placeholder="teammate@email.com"
                      className="px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs w-44"
                    />
                    <select
                      value={inviteRole}
                      onChange={(e) => setInviteRole(e.target.value)}
                      className="px-2 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs"
                    >
                      <option value="editor">Editor</option>
                      <option value="viewer">Viewer</option>
                    </select>
                    <button
                      type="submit"
                      className="px-3 py-1.5 rounded-lg bg-violet-600 text-white text-xs font-semibold flex items-center gap-1"
                    >
                      <MailPlus className="w-3.5 h-3.5" />
                      <span>Invite</span>
                    </button>
                  </form>
                )}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <div className="text-xs font-bold text-slate-900 dark:text-white">Members ({selectedWs.members.length})</div>
                  {selectedWs.members.map((m) => (
                    <div key={m.user_id} className="p-2.5 rounded-xl bg-slate-100/70 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs">
                      <div className="flex items-center gap-2">
                        <div className={`w-6 h-6 rounded-lg bg-gradient-to-tr ${m.avatar_color} flex items-center justify-center text-[10px] font-bold text-white`}>
                          {m.username.slice(0, 1).toUpperCase()}
                        </div>
                        <div>
                          <div className="font-semibold text-slate-900 dark:text-white">{m.full_name}</div>
                          <div className="text-[10px] text-slate-500">@{m.username}</div>
                        </div>
                      </div>
                      <span className="font-mono text-[10px] uppercase text-cyan-400">{m.role}</span>
                    </div>
                  ))}
                </div>

                <div className="space-y-2">
                  <div className="text-xs font-bold text-slate-900 dark:text-white flex items-center gap-1.5">
                    <Activity className="w-3.5 h-3.5 text-emerald-400" />
                    <span>Team Activity</span>
                  </div>
                  <div className="space-y-1.5 max-h-48 overflow-y-auto">
                    {selectedWs.activities.map((a) => (
                      <div key={a.id} className="p-2.5 rounded-xl bg-slate-100/70 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 text-[11px]">
                        <span className="font-semibold text-cyan-400">@{a.actor}</span>{' '}
                        <span className="text-slate-600 dark:text-slate-300">{a.detail}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* Shared Resources */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2 border-t border-slate-200 dark:border-slate-800">
                <div className="space-y-2">
                  <div className="text-xs font-bold flex items-center gap-1.5">
                    <FolderGit2 className="w-3.5 h-3.5 text-violet-400" />
                    <span>Shared Projects ({selectedWs.shared_projects.length})</span>
                  </div>
                  {selectedWs.shared_projects.map((p) => (
                    <button
                      key={p.id}
                      type="button"
                      onClick={() => onNavigate('projects')}
                      className="w-full text-left p-2.5 rounded-xl bg-slate-100/70 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 text-xs flex justify-between"
                    >
                      <span className="font-semibold">{p.name}</span>
                      <span className="font-mono text-[10px] text-cyan-400">{p.completion_pct}%</span>
                    </button>
                  ))}
                </div>

                <div className="space-y-2">
                  <div className="text-xs font-bold flex items-center gap-1.5">
                    <MessageSquare className="w-3.5 h-3.5 text-cyan-400" />
                    <span>Shared AI Sessions ({selectedWs.shared_conversations.length})</span>
                  </div>
                  {selectedWs.shared_conversations.map((c) => (
                    <button
                      key={c.id}
                      type="button"
                      onClick={() => onNavigate('studio')}
                      className="w-full text-left p-2.5 rounded-xl bg-slate-100/70 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 text-xs flex justify-between"
                    >
                      <span className="truncate">{c.title}</span>
                      <span className="font-mono text-[10px] text-violet-400">{c.mode}</span>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="h-64 rounded-2xl glass-panel flex items-center justify-center text-xs text-slate-500">
              Create or select a team workspace to view shared resources.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
