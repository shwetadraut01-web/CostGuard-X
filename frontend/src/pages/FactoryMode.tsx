import React, { useEffect, useState } from 'react';
import { Factory, Zap, Cpu, AlertTriangle } from 'lucide-react';
import { api } from '../services/api';
import type { CurrencyCode } from '../utils/currency';
import { formatCurrency } from '../utils/currency';

interface FactoryModeProps {
  currency?: CurrencyCode;
}

export const FactoryModePage: React.FC<FactoryModeProps> = ({ currency = 'USD' }) => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      setLoading(true);
      try {
        const res = await api.getFactoryAnalysis();
        setData(res.factory);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading || !data) {
    return <div className="p-6 text-xs text-slate-500">Running CostGuard-X pipeline on manufacturing floor telemetry...</div>;
  }

  const { summary, machines = [] } = data;

  return (
    <div className="space-y-6">
      <div>
        <div className="flex items-center space-x-2">
          <Factory className="h-5 w-5 text-[#0A66C2]" />
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">Factory Mode — Manufacturing Cost Intelligence</h2>
        </div>
        <p className="text-xs text-slate-500 mt-1">
          Reuses CostGuard-X deterministic pipeline (Feature Engineer &rarr; MAD Z-Score &rarr; Waste Fingerprint) mapped to machine energy cost &amp; utilization.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-xs">
          <div className="flex items-center justify-between text-xs font-bold text-slate-500">
            <span>Machine Energy Cost (30d)</span>
            <Zap className="h-4 w-4 text-[#0A66C2]" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">
            {formatCurrency(summary.total_machine_energy_cost, currency)}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">{summary.machines_monitored} active industrial machines</div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-xs">
          <div className="flex items-center justify-between text-xs font-bold text-slate-500">
            <span>Production Cost per Unit</span>
            <Cpu className="h-4 w-4 text-indigo-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">
            {formatCurrency(summary.avg_production_cost_per_unit, currency)}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">Energy spend divided by total units produced</div>
        </div>

        <div className="bg-white border border-rose-200 rounded-xl p-5 shadow-xs">
          <div className="flex items-center justify-between text-xs font-bold text-rose-700">
            <span>Idle Machine Cost</span>
            <AlertTriangle className="h-4 w-4 text-rose-600" />
          </div>
          <div className="text-2xl font-bold text-rose-600 mt-2">
            {formatCurrency(summary.idle_machine_cost, currency)}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">{summary.anomalies_detected} statistical energy anomalies flagged</div>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-xs">
        <div className="px-5 py-3.5 border-b border-slate-200 bg-slate-50">
          <h3 className="text-sm font-bold text-slate-900">Machine-Level Energy &amp; Utilization Telemetry</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 text-slate-500 uppercase text-[10px] border-b border-slate-200">
              <tr>
                <th className="px-4 py-3">Machine ID</th>
                <th className="px-4 py-3">Production Line</th>
                <th className="px-4 py-3 text-right">Energy Cost</th>
                <th className="px-4 py-3 text-right">Utilization %</th>
                <th className="px-4 py-3 text-right">Units Produced</th>
                <th className="px-4 py-3 text-right">Cost / Unit</th>
                <th className="px-4 py-3">Fingerprint Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {machines.map((m: any) => (
                <tr key={m.machine_id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-mono font-bold text-[#0A66C2]">{m.machine_id}</td>
                  <td className="px-4 py-3 text-slate-700">{m.production_line}</td>
                  <td className="px-4 py-3 text-right font-semibold">{formatCurrency(m.total_energy_cost, currency)}</td>
                  <td className="px-4 py-3 text-right">{m.avg_utilization_pct}%</td>
                  <td className="px-4 py-3 text-right">{Number(m.total_units_produced).toLocaleString()}</td>
                  <td className="px-4 py-3 text-right font-mono">{formatCurrency(m.production_cost_per_unit, currency)}</td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                      m.is_waste ? 'bg-rose-50 text-rose-700 border border-rose-200' : 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                    }`}>
                      {m.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
