import React, { useEffect, useState } from 'react';
import { Activity, AlertCircle, Shield, Users } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import {
  fetchAdminAuditLogs,
  fetchAdminOverview,
  fetchAdminUsers,
  updateAdminUser,
} from '../services/api';
import { User } from '../types';

export const AdminConsole: React.FC = () => {
  const { user } = useAuth();
  const [overview, setOverview] = useState<Record<string, any> | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [logs, setLogs] = useState<Array<Record<string, any>>>([]);
  const [error, setError] = useState<string | null>(null);

  const loadAdminData = async () => {
    try {
      const [ov, us, lg] = await Promise.all([
        fetchAdminOverview(),
        fetchAdminUsers(),
        fetchAdminAuditLogs(),
      ]);
      setOverview(ov);
      setUsers(us.items);
      setLogs(lg.items);
    } catch (err: any) {
      setError(err.message);
    }
  };

  useEffect(() => {
    if (user?.role === 'admin') {
      loadAdminData();
    }
  }, [user]);

  if (!user || user.role !== 'admin') {
    return (
      <div className="rounded-2xl glass-panel p-8 text-center space-y-2 max-w-lg mx-auto mt-10 border border-rose-500/30">
        <Shield className="w-10 h-10 text-rose-400 mx-auto" />
        <h2 className="text-base font-bold text-slate-900 dark:text-white">Administrator Access Required</h2>
        <p className="text-xs text-slate-500">
          This area is protected by RBAC. Sign in with an administrator account to inspect platform telemetry and manage users.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <Shield className="w-5 h-5 text-violet-400" />
          <span>Platform Admin & Observability Console</span>
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          RBAC user governance, AI provider configuration status, and security audit telemetry.
        </p>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}

      {overview && (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            {[
              { label: 'Total Users', val: overview.metrics.total_users },
              { label: 'AI Studio Calls', val: overview.metrics.total_ai_requests },
              { label: 'Sandbox Runs', val: overview.metrics.total_executions },
              { label: 'Projects / Teams', val: `${overview.metrics.total_projects} / ${overview.metrics.total_workspaces}` },
            ].map((m) => (
              <div key={m.label} className="rounded-2xl glass-panel p-4 space-y-1">
                <div className="text-xs text-slate-500">{m.label}</div>
                <div className="text-2xl font-bold font-mono text-slate-900 dark:text-white">{m.val}</div>
              </div>
            ))}
          </div>

          <div className="rounded-2xl glass-panel p-4 flex flex-wrap items-center justify-between gap-3 text-xs font-mono">
            <div>
              AI Provider: <strong className="text-cyan-400">{overview.ai_configuration.provider}</strong> ({overview.ai_configuration.model})
            </div>
            <div className={overview.ai_configuration.live_llm_ready ? 'text-emerald-400' : 'text-amber-400'}>
              {overview.ai_configuration.live_llm_ready ? 'Live API Key Active' : 'Deterministic / Offline AST Mode'}
            </div>
          </div>
        </>
      )}

      {/* User Management Table */}
      <div className="rounded-2xl glass-panel overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-200 dark:border-slate-800 flex items-center gap-2 text-xs font-bold">
          <Users className="w-4 h-4 text-cyan-400" />
          <span>User Accounts & Role Permissions ({users.length})</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-100/80 dark:bg-slate-950/60 font-mono text-[11px] text-slate-500 border-b border-slate-200 dark:border-slate-800">
              <tr>
                <th className="px-4 py-2.5">USER</th>
                <th className="px-4 py-2.5">EMAIL</th>
                <th className="px-4 py-2.5">ROLE</th>
                <th className="px-4 py-2.5">USAGE</th>
                <th className="px-4 py-2.5">STATUS</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200/70 dark:divide-slate-800/60">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-3 font-semibold">{u.full_name} <span className="text-slate-500 font-mono">@{u.username}</span></td>
                  <td className="px-4 py-3 font-mono text-slate-500">{u.email}</td>
                  <td className="px-4 py-3">
                    <select
                      value={u.role}
                      disabled={u.id === user.id}
                      onChange={async (e) => {
                        const updated = await updateAdminUser(u.id, { role: e.target.value });
                        setUsers((prev) => prev.map((x) => (x.id === updated.id ? updated : x)));
                      }}
                      className="px-2 py-1 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 text-xs font-mono"
                    >
                      <option value="developer">developer</option>
                      <option value="viewer">viewer</option>
                      <option value="admin">admin</option>
                    </select>
                  </td>
                  <td className="px-4 py-3 font-mono text-[11px] text-slate-500">
                    {u.ai_requests_count} AI • {u.executions_count} runs
                  </td>
                  <td className="px-4 py-3">
                    <button
                      type="button"
                      disabled={u.id === user.id}
                      onClick={async () => {
                        const updated = await updateAdminUser(u.id, { is_active: !u.is_active });
                        setUsers((prev) => prev.map((x) => (x.id === updated.id ? updated : x)));
                      }}
                      className={`px-2.5 py-1 rounded-full text-[10px] font-mono ${
                        u.is_active ? 'bg-emerald-500/15 text-emerald-400' : 'bg-rose-500/15 text-rose-400'
                      }`}
                    >
                      {u.is_active ? 'ACTIVE' : 'SUSPENDED'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Audit Log Stream */}
      <div className="rounded-2xl glass-panel overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-200 dark:border-slate-800 flex items-center gap-2 text-xs font-bold">
          <Activity className="w-4 h-4 text-violet-400" />
          <span>Recent Security & Telemetry Audit Log</span>
        </div>
        <div className="max-h-64 overflow-y-auto divide-y divide-slate-200/70 dark:divide-slate-800/60 text-xs font-mono">
          {logs.map((lg) => (
            <div key={lg.id} className="px-4 py-2.5 flex items-center justify-between gap-3">
              <div className="truncate">
                <span className={lg.status === 'success' ? 'text-emerald-400' : 'text-rose-400'}>[{lg.status}]</span>{' '}
                <span className="text-slate-900 dark:text-slate-100">{lg.action}</span>{' '}
                <span className="text-slate-500">({lg.resource_type})</span>
              </div>
              <span className="text-[10px] text-slate-500 shrink-0">{lg.created_at.slice(0, 19)}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
