import React, { useState } from 'react';
import { Lock, X, ShieldCheck, AlertCircle } from 'lucide-react';
import { api } from '../services/api';
import type { AuthUser } from '../types';

interface LoginModalProps {
  isOpen: boolean;
  onClose: () => void;
  onLoginSuccess: (user: AuthUser) => void;
}

export const LoginModal: React.FC<LoginModalProps> = ({ isOpen, onClose, onLoginSuccess }) => {
  const [username, setUsername] = useState('owner');
  const [password, setPassword] = useState('owner123');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await api.login(username, password);
      if (res?.access_token) {
        window.localStorage.setItem('costguard_jwt', res.access_token);
        window.localStorage.setItem('costguard_user', JSON.stringify(res.user));
        onLoginSuccess(res.user);
        onClose();
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Login failed. Start local backend or check credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white border border-slate-200 rounded-2xl shadow-xl max-w-sm w-full overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 bg-slate-50 flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <Lock className="h-4 w-4 text-[#0A66C2]" />
            <h3 className="text-sm font-bold text-slate-900">CostGuard-X Company Login</h3>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-700">
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-5 space-y-3">
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => { setUsername('owner'); setPassword('owner123'); }}
              className="text-[11px] font-bold py-1.5 px-2 rounded-lg border border-blue-200 bg-blue-50 text-[#0A66C2]"
            >
              Demo Owner (Full)
            </button>
            <button
              type="button"
              onClick={() => { setUsername('employee'); setPassword('employee123'); }}
              className="text-[11px] font-bold py-1.5 px-2 rounded-lg border border-slate-200 bg-slate-50 text-slate-700"
            >
              Demo Employee (View)
            </button>
          </div>

          <div>
            <label className="block text-[11px] font-bold text-slate-700 mb-1">Username</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
            />
          </div>
          <div>
            <label className="block text-[11px] font-bold text-slate-700 mb-1">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
            />
          </div>

          {error && (
            <div className="text-xs text-rose-700 bg-rose-50 border border-rose-200 px-3 py-2 rounded-lg flex items-center space-x-1.5">
              <AlertCircle className="h-3.5 w-3.5 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-[#0A66C2] hover:bg-[#084e96] text-white text-xs font-bold py-2.5 rounded-lg flex items-center justify-center space-x-1.5"
          >
            <ShieldCheck className="h-4 w-4" />
            <span>{loading ? 'Signing in...' : 'Sign In (JWT Auth)'}</span>
          </button>
        </form>
      </div>
    </div>
  );
};
