import React, { useEffect, useState } from 'react';
import type {
  SummaryKPIs,
  ServiceCost,
  EnvironmentCost,
  DailyTrend,
  WasteCase,
  HiddenCostsSummary,
  ForecastResponse,
  PredictiveAlert,
} from '../types';
import { MetricCard } from '../components/MetricCard';
import { CostChart } from '../components/CostChart';
import {
  DollarSign,
  TrendingUp,
  AlertTriangle,
  PiggyBank,
  Flame,
  Upload,
  EyeOff,
  FileDown,
  Calendar,
  Activity,
} from 'lucide-react';
import type { CurrencyCode } from '../utils/currency';
import { formatCurrency, formatJapaneseDate, getJapaneseFiscalYear } from '../utils/currency';
import type { Language } from '../utils/i18n';
import { api } from '../services/api';
import { exportToPdf } from '../utils/exportReport';

interface ExecDashboardProps {
  kpis: SummaryKPIs | null;
  services: ServiceCost[];
  environments: EnvironmentCost[];
  dailyTrends: DailyTrend[];
  wasteCases: WasteCase[];
  currency?: CurrencyCode;
  language?: Language;
  theme?: 'light' | 'dark';
  onOpenUploadModal?: () => void;
}

export const ExecutiveDashboardPage: React.FC<ExecDashboardProps> = ({
  kpis,
  services,
  environments,
  dailyTrends,
  wasteCases,
  currency = 'USD',
  language = 'en',
  theme = 'light',
  onOpenUploadModal,
}) => {
  const isDark = theme === 'dark';
  const [hiddenCosts, setHiddenCosts] = useState<HiddenCostsSummary | null>(null);
  const [forecast, setForecast] = useState<ForecastResponse | null>(null);
  const [predictiveAlerts, setPredictiveAlerts] = useState<PredictiveAlert[]>([]);
  const [showJapaneseFY, setShowJapaneseFY] = useState<boolean>(language === 'ja');
  const [downloadingPdf, setDownloadingPdf] = useState<boolean>(false);

  useEffect(() => {
    (async () => {
      try {
        const [hidRes, fcRes, predRes] = await Promise.all([
          api.getHiddenCosts(),
          api.getForecast(30),
          api.getPredictiveAlerts(),
        ]);
        if (hidRes?.hidden_costs) setHiddenCosts(hidRes.hidden_costs);
        if (fcRes?.forecast) setForecast(fcRes.forecast);
        if (predRes?.predictive_alerts) setPredictiveAlerts(predRes.predictive_alerts);
      } catch {
        // Fallback already handled inside api.ts
      }
    })();
  }, [kpis]);

  if (!kpis) {
    return (
      <div className={`${isDark ? 'text-slate-400' : 'text-slate-500'} p-6 font-medium`}>
        Loading executive dashboard...
      </div>
    );
  }

  const handleDownloadJapanesePdf = async () => {
    setDownloadingPdf(true);
    try {
      const blob = await api.downloadMonthlyPdf();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `CostGuard_X_Monthly_Report_${new Date().toISOString().slice(0, 10)}.pdf`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
    } catch {
      exportToPdf(wasteCases, kpis, currency);
    } finally {
      setDownloadingPdf(false);
    }
  };

  const trendDates = dailyTrends.map((d) => d.date);
  const trendCosts = dailyTrends.map((d) => d.cost);

  const dailyTrendPlotData = [
    {
      x: trendDates,
      y: trendCosts,
      type: 'scatter',
      mode: 'lines+markers',
      marker: { color: '#2563eb', size: 5 },
      line: { color: '#2563eb', width: 2.5 },
      name: 'Daily Cost ($)',
    },
  ];

  const servicePlotData = [
    {
      labels: services.map((s) => s.service),
      values: services.map((s) => s.cost),
      type: 'pie',
      hole: 0.4,
      marker: {
        colors: ['#2563eb', '#7c3aed', '#059669', '#d97706', '#dc2626'],
      },
      textinfo: 'label+percent',
      textfont: { color: '#ffffff', size: 10 },
    },
  ];

  const envPlotData = [
    {
      x: environments.map((e) => e.environment.toUpperCase()),
      y: environments.map((e) => e.cost),
      type: 'bar',
      marker: { color: '#4f46e5' },
    },
  ];

  const forecastPlotData = forecast
    ? [
        {
          x: forecast.history.map((h) => h.date),
          y: forecast.history.map((h) => h.actual_cost),
          type: 'scatter',
          mode: 'lines',
          line: { color: '#0A66C2', width: 2.5 },
          name: 'Actual Spend ($)',
        },
        {
          x: forecast.forecast.map((f) => f.date),
          y: forecast.forecast.map((f) => f.predicted_cost),
          type: 'scatter',
          mode: 'lines',
          line: { color: '#059669', width: 2.5, dash: 'dash' },
          name: '30-Day Forecast ($)',
        },
        {
          x: forecast.forecast.map((f) => f.date),
          y: forecast.forecast.map((f) => f.upper_bound),
          type: 'scatter',
          mode: 'lines',
          line: { color: '#94a3b8', width: 1, dash: 'dot' },
          name: 'Upper Bound',
        },
        {
          x: forecast.forecast.map((f) => f.date),
          y: forecast.forecast.map((f) => f.lower_bound),
          type: 'scatter',
          mode: 'lines',
          line: { color: '#94a3b8', width: 1, dash: 'dot' },
          name: 'Lower Bound',
        },
      ]
    : [];

  const wasteCategoryCounts: { [cat: string]: number } = {};
  wasteCases
    .filter((w) => w.is_waste)
    .forEach((w) => {
      wasteCategoryCounts[w.category] = (wasteCategoryCounts[w.category] || 0) + 1;
    });

  const effectiveCurrency: CurrencyCode = showJapaneseFY ? 'JPY' : currency;
  const jpDateToday = formatJapaneseDate(new Date());
  const jpFY = getJapaneseFiscalYear(new Date());

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className={`text-xl font-bold tracking-tight ${isDark ? 'text-white' : 'text-slate-900'}`}>
            Executive FinOps Dashboard
          </h2>
          <p className={`text-xs ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
            High-level cloud cost spend overview, service distribution, forecasting, and waste breakdown.
            {showJapaneseFY && (
              <span className="ml-2 font-bold text-[#0A66C2]">
                • {jpFY} ({jpDateToday})
              </span>
            )}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setShowJapaneseFY((v) => !v)}
            className={`flex items-center space-x-1.5 px-3 py-2 rounded-lg text-xs font-bold border transition ${
              showJapaneseFY
                ? 'bg-[#E6F0FF] text-[#0A66C2] border-[#BEDBFF]'
                : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-50'
            }`}
          >
            <Calendar className="h-3.5 w-3.5" />
            <span>{showJapaneseFY ? `Japanese FY: ${jpFY}` : 'Show in Japanese Fiscal Year'}</span>
          </button>

          <button
            type="button"
            onClick={handleDownloadJapanesePdf}
            disabled={downloadingPdf}
            className="flex items-center space-x-1.5 px-3.5 py-2 rounded-lg border border-emerald-300 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 text-xs font-bold transition"
          >
            <FileDown className="h-3.5 w-3.5" />
            <span>{downloadingPdf ? 'Generating...' : 'Export Report - 日本語 PDF'}</span>
          </button>

          {onOpenUploadModal && (
            <button
              type="button"
              onClick={onOpenUploadModal}
              className="flex items-center space-x-1.5 px-4 py-2 rounded-lg bg-[#0A66C2] hover:bg-[#084e96] text-white text-xs font-bold shadow-xs transition"
            >
              <Upload className="h-3.5 w-3.5" />
              <span>Upload AWS Cost Data</span>
            </button>
          )}
        </div>
      </div>

      {/* Feature 8: Predictive Anomaly Early Warning (Additional Isolation Forest Layer) */}
      {predictiveAlerts.length > 0 && (
        <div className="bg-amber-50 border border-amber-300 rounded-xl px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center space-x-2.5 text-amber-900 text-xs">
            <Activity className="h-4 w-4 text-amber-700 shrink-0" />
            <div>
              <span className="font-bold">Predictive Layer (Isolation Forest): </span>
              <span>{predictiveAlerts[0].warning_message}</span>
            </div>
          </div>
          <span className="text-[11px] font-bold bg-amber-100 text-amber-900 px-2.5 py-0.5 rounded-full border border-amber-300">
            Risk Score: {predictiveAlerts[0].risk_score}%
          </span>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
        <MetricCard
          title="Total Cloud Spend"
          value={formatCurrency(kpis.total_spend, effectiveCurrency)}
          subtitle={showJapaneseFY ? `${jpFY} • ${jpDateToday}` : '60-Day Aggregate'}
          icon={DollarSign}
          color="blue"
          theme={theme}
        />
        <MetricCard
          title="Recent 7-Day Spend"
          value={formatCurrency(kpis.recent_7d_spend, effectiveCurrency)}
          trend={`${kpis.spend_pct_change_7d > 0 ? '+' : ''}${kpis.spend_pct_change_7d}%`}
          trendType={kpis.spend_pct_change_7d > 5 ? 'negative' : 'positive'}
          icon={TrendingUp}
          color="indigo"
          theme={theme}
        />
        <MetricCard
          title="Flagged Anomalies"
          value={kpis.total_anomalies}
          subtitle="Statistical baseline deviations"
          icon={AlertTriangle}
          color="amber"
          theme={theme}
        />
        <MetricCard
          title="Potential Avoidable Spend"
          value={`${formatCurrency(kpis.total_avoidable_monthly_spend, effectiveCurrency)}/mo`}
          subtitle={`Avg Waste Confidence: ${kpis.avg_waste_confidence}%`}
          icon={PiggyBank}
          color="emerald"
          theme={theme}
        />
      </div>

      {/* Feature 2: Hidden Cost Finder Card */}
      {hiddenCosts && (
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-xs space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
            <div className="flex items-center space-x-2.5">
              <div className="p-2 rounded-lg bg-rose-50 text-rose-600">
                <EyeOff className="h-4 w-4" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-slate-900">Hidden Cost Finder</h3>
                <p className="text-xs font-bold text-rose-600">
                  Hidden Cost: {formatCurrency(hiddenCosts.total_monthly_hidden_cost, effectiveCurrency)}/month in {hiddenCosts.resource_count} resources
                </p>
              </div>
            </div>
            <span className="text-[11px] font-bold bg-slate-100 text-slate-700 px-2.5 py-1 rounded-md">
              Untagged • Idle EBS • Old S3 Versions • Cross-Region Transfer
            </span>
          </div>

          {hiddenCosts.items.length === 0 ? (
            <p className="text-xs text-slate-500">No hidden cost signatures found in current dataset.</p>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {hiddenCosts.items.slice(0, 6).map((item, idx) => (
                <div key={`${item.resource_id}-${idx}`} className="border border-slate-200 rounded-lg p-3 bg-slate-50 flex flex-col justify-between gap-2">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs font-bold text-[#0A66C2]">{item.resource_id}</span>
                    <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200">
                      {item.hidden_type}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-600">{item.reason}</p>
                  <div className="flex items-center justify-between pt-1 border-t border-slate-200/70">
                    <span className="text-xs font-bold text-rose-600">
                      {formatCurrency(item.monthly_cost, effectiveCurrency)}/mo
                    </span>
                    <span className="text-[10px] font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">
                      Action: {item.recommended_action}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Feature 4: 30-Day Cost Forecasting */}
      {forecast && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-xs flex flex-col justify-between">
            <div className="space-y-3">
              <div className="text-xs font-bold text-[#0A66C2] uppercase">30-Day Forecast ({forecast.model_used})</div>
              <div className="text-2xl font-bold text-slate-900">
                Forecast Next Month: {formatCurrency(forecast.forecast_next_30d_total, effectiveCurrency)}
              </div>
              <div className={`inline-block text-xs font-bold px-2.5 py-1 rounded-md ${
                forecast.pct_change > 0 ? 'bg-rose-50 text-rose-700' : 'bg-emerald-50 text-emerald-700'
              }`}>
                {forecast.pct_change >= 0 ? `${forecast.pct_change}% higher` : `${Math.abs(forecast.pct_change)}% lower`} vs current 30d ({formatCurrency(forecast.current_30d_total, effectiveCurrency)})
              </div>
              <p className="text-[11px] text-slate-500 leading-relaxed">
                Generated using historical daily AWS expenditure with 90% confidence interval bounds (upper/lower).
              </p>
            </div>
          </div>

          <div className="lg:col-span-2">
            <CostChart data={forecastPlotData} title="Actual vs Forecasted (Next 30 Days)" theme={theme} />
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <CostChart data={dailyTrendPlotData} title="Daily Cloud Spending Trend ($)" theme={theme} />
        </div>
        <div>
          <CostChart data={servicePlotData} title="Spend Distribution by AWS Service" theme={theme} />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <CostChart data={envPlotData} title="Cloud Spend by Environment" theme={theme} />

        <div
          className={`${
            isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200 shadow-sm'
          } border rounded-xl p-5 space-y-4`}
        >
          <h3 className={`text-sm font-semibold ${isDark ? 'text-white' : 'text-slate-900'}`}>
            Waste Category Distribution
          </h3>
          <div className="space-y-3">
            {Object.entries(wasteCategoryCounts).map(([cat, count]) => (
              <div
                key={cat}
                className={`flex items-center justify-between p-3 rounded-lg border ${
                  isDark ? 'bg-slate-800/60 border-slate-700/60' : 'bg-slate-50 border-slate-200'
                }`}
              >
                <div className="flex items-center space-x-2.5">
                  <Flame className="h-4 w-4 text-rose-500" />
                  <span className={`text-xs font-semibold ${isDark ? 'text-slate-200' : 'text-slate-800'}`}>{cat}</span>
                </div>
                <span
                  className={`px-2.5 py-1 rounded text-xs font-bold ${
                    isDark ? 'bg-red-500/10 text-red-400 border border-red-500/20' : 'bg-rose-50 text-rose-800 border border-rose-200'
                  }`}
                >
                  {count} {count === 1 ? 'case' : 'cases'}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
