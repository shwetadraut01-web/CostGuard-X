import React, { useEffect, useState } from 'react';
import { BellRing, CheckCircle2, Clock, ShieldAlert } from 'lucide-react';
import { api } from '../services/api';
import type { FinOpsAlert } from '../types';
import type { CurrencyCode } from '../utils/currency';
import { formatCurrency } from '../utils/currency';
import type { Language } from '../utils/i18n';

interface AlertsPageProps {
  currency?: CurrencyCode;
  language?: Language;
}

export const AlertsPage: React.FC<AlertsPageProps> = ({ currency = 'USD', language = 'en' }) => {
  const [alerts, setAlerts] = useState<FinOpsAlert[]>([]);
  const [loading, setLoading] = useState(true);
  const [showJapaneseMorning, setShowJapaneseMorning] = useState(language === 'ja');
  const [actionError, setActionError] = useState<string | null>(null);

  const isEmployeeRole = () => {
    if (typeof window === 'undefined') return false;
    try {
      const raw = window.localStorage.getItem('costguard_user');
      return raw ? JSON.parse(raw)?.role === 'Employee' : false;
    } catch {
      return false;
    }
  };

  const fetchAlerts = async () => {
    setLoading(true);
    try {
      const res = await api.getAlerts();
      setAlerts(res.alerts || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAlerts();
  }, []);

  const handleResolve = async (alertId: string) => {
    setActionError(null);
    if (isEmployeeRole()) {
      setActionError('Owner role required to resolve alerts (Employee role is view-only).');
      return;
    }
    try {
      await api.resolveAlert(alertId);
      setAlerts((prev) => prev.map((a) => (a.alert_id === alertId ? { ...a, status: 'Resolved' } : a)));
    } catch (err: any) {
      if (err?.response?.status === 403) {
        setActionError(err?.response?.data?.detail || 'Owner role required (403 Forbidden).');
        return;
      }
      setAlerts((prev) => prev.map((a) => (a.alert_id === alertId ? { ...a, status: 'Resolved' } : a)));
    }
  };

  const handleSnooze = async (alertId: string) => {
    setActionError(null);
    if (isEmployeeRole()) {
      setActionError('Owner role required to snooze alerts (Employee role is view-only).');
      return;
    }
    try {
      await api.snoozeAlert(alertId, 24);
      setAlerts((prev) => prev.map((a) => (a.alert_id === alertId ? { ...a, status: 'Snoozed' } : a)));
    } catch (err: any) {
      if (err?.response?.status === 403) {
        setActionError(err?.response?.data?.detail || 'Owner role required (403 Forbidden).');
        return;
      }
      setAlerts((prev) => prev.map((a) => (a.alert_id === alertId ? { ...a, status: 'Snoozed' } : a)));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <BellRing className="h-5 w-5 text-rose-600" />
            <h2 className="text-xl font-bold text-slate-900 tracking-tight">Real-Time Cost Alert Engine</h2>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Triggered when Statistical Detector flags Critical + Confidence &ge; 80%. Daily pipeline: 8:30 AM IST • Daily report: 9:00 AM IST / 9:00 AM JST.
          </p>
        </div>

        <button
          onClick={() => setShowJapaneseMorning((v) => !v)}
          className={`px-3 py-1.5 rounded-lg text-xs font-bold border transition ${
            showJapaneseMorning ? 'bg-[#0A66C2] text-white border-[#0A66C2]' : 'bg-white text-slate-700 border-slate-300'
          }`}
        >
          {showJapaneseMorning ? 'Showing 9:00 AM JST (日本語通知)' : 'Preview 9:00 AM JST Alert (日本語)'}
        </button>
      </div>

      {actionError && (
        <div className="bg-rose-50 border border-rose-200 text-rose-700 text-xs font-semibold px-4 py-2.5 rounded-xl">
          {actionError}
        </div>
      )}

      {loading ? (
        <div className="p-6 text-xs text-slate-500">Loading active FinOps alerts...</div>
      ) : alerts.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-xl p-8 text-center text-xs text-slate-500">
          No critical high-confidence alerts triggered right now.
        </div>
      ) : (
        <div className="space-y-4">
          {alerts.map((a) => (
            <div key={a.alert_id} className="bg-white border border-slate-200 rounded-xl p-5 shadow-xs space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
                <div className="flex items-center space-x-2.5">
                  <ShieldAlert className={`h-5 w-5 ${a.status === 'Resolved' ? 'text-emerald-600' : 'text-rose-600'}`} />
                  <span className="font-mono text-sm font-bold text-slate-900">{a.resource}</span>
                  <span className="text-xs px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-semibold">{a.service}</span>
                  <span className={`text-[11px] px-2 py-0.5 rounded-full font-bold ${
                    a.status === 'Resolved'
                      ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                      : a.status === 'Snoozed'
                      ? 'bg-amber-50 text-amber-700 border border-amber-200'
                      : 'bg-rose-50 text-rose-700 border border-rose-200'
                  }`}>
                    {a.status}
                  </span>
                </div>

                <div className="flex items-center space-x-2">
                  <button
                    onClick={() => handleSnooze(a.alert_id)}
                    disabled={a.status === 'Resolved'}
                    className="flex items-center space-x-1 px-3 py-1.5 rounded-lg border border-amber-300 bg-amber-50 text-amber-800 text-xs font-bold hover:bg-amber-100 disabled:opacity-40"
                  >
                    <Clock className="h-3.5 w-3.5" />
                    <span>Snooze (24h)</span>
                  </button>
                  <button
                    onClick={() => handleResolve(a.alert_id)}
                    disabled={a.status === 'Resolved'}
                    className="flex items-center space-x-1 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold disabled:opacity-40"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    <span>Mark as Resolved</span>
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-5 gap-3 text-xs">
                <div>
                  <div className="text-slate-400 text-[10px] font-bold uppercase">Cost Change</div>
                  <div className="font-bold text-rose-600">+{a.cost_change_pct}%</div>
                </div>
                <div>
                  <div className="text-slate-400 text-[10px] font-bold uppercase">Confidence</div>
                  <div className="font-bold text-slate-900">{a.confidence}%</div>
                </div>
                <div>
                  <div className="text-slate-400 text-[10px] font-bold uppercase">Potential Saving</div>
                  <div className="font-bold text-emerald-600">{formatCurrency(a.saving, currency)}/mo</div>
                </div>
                <div className="col-span-2">
                  <div className="text-slate-400 text-[10px] font-bold uppercase">Recommended Action</div>
                  <div className="font-semibold text-slate-800">{a.action}</div>
                </div>
              </div>

              <div className="bg-slate-50 border border-slate-200 rounded-lg p-3 text-xs text-slate-700 whitespace-pre-line">
                {showJapaneseMorning ? a.message_ja : `Cause: ${a.cause}`}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
