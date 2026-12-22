import axios from 'axios';
import type { SummaryKPIs, ServiceCost, EnvironmentCost, DailyTrend, AnomalyRecord, WasteCase } from '../types';

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";
const AWS_API_URL = API_BASE.endsWith('/api') ? API_BASE : `${API_BASE}/api`;
const LOCAL_API_URL = "http://localhost:8000/api";

const MOCK_KPIS: SummaryKPIs = {
  total_spend: 84250.60,
  recent_7d_spend: 11420.80,
  spend_pct_change_7d: 14.2,
  total_resources: 42,
  total_services: 5,
  total_anomalies: 8,
  total_waste_cases: 6,
  total_avoidable_monthly_spend: 3820.10,
  avg_waste_confidence: 91.4
};

const MOCK_SERVICES: ServiceCost[] = [
  { service: 'Amazon EC2', cost: 38450.0, percentage: 45.6 },
  { service: 'Amazon RDS', cost: 21200.0, percentage: 25.2 },
  { service: 'Amazon S3', cost: 12400.0, percentage: 14.7 },
  { service: 'AWS Lambda', cost: 7200.0, percentage: 8.5 },
  { service: 'Amazon EBS', cost: 5000.6, percentage: 6.0 }
];

const MOCK_ENVIRONMENTS: EnvironmentCost[] = [
  { environment: 'Development', cost: 42100.0, percentage: 50.0 },
  { environment: 'Production', cost: 29500.0, percentage: 35.0 },
  { environment: 'Staging', cost: 12650.6, percentage: 15.0 }
];

const MOCK_DAILY_TRENDS: DailyTrend[] = Array.from({ length: 30 }, (_, i) => {
  const d = new Date();
  d.setDate(d.getDate() - (29 - i));
  const base = 2500 + Math.sin(i / 2) * 300;
  const isSpike = i === 22 || i === 27;
  return {
    date: d.toISOString().split('T')[0],
    cost: Math.round((base + (isSpike ? 1800 : 0)) * 100) / 100
  };
});

const MOCK_ANOMALIES: AnomalyRecord[] = [
  {
    resource_id: 'i-09823abc4567def89',
    timestamp: '2026-09-08T08:30:00Z',
    service: 'Amazon EC2',
    region: 'us-east-1',
    environment: 'Development',
    application: 'Payment-Gateway',
    anomaly_status: 'ACTIVE',
    anomaly_score: 94.5,
    detection_method: 'Standard Z-Score & Robust MAD',
    z_score: 4.82,
    robust_mad_z_score: 5.10,
    baseline_cost: 12.50,
    current_cost: 89.20,
    deviation_amount: 76.70,
    severity: 'High'
  },
  {
    resource_id: 'db-prod-aurora-cluster-01',
    timestamp: '2026-09-10T14:15:00Z',
    service: 'Amazon RDS',
    region: 'us-east-1',
    environment: 'Production',
    application: 'Core-API',
    anomaly_status: 'ACTIVE',
    anomaly_score: 88.0,
    detection_method: 'Robust MAD Z-Score',
    z_score: 3.45,
    robust_mad_z_score: 3.80,
    baseline_cost: 45.00,
    current_cost: 125.00,
    deviation_amount: 80.00,
    severity: 'High'
  }
];

const MOCK_WASTE_CASES: WasteCase[] = [
  {
    resource_id: 'i-09823abc4567def89',
    service: 'Amazon EC2',
    instance_type: 't3.xlarge',
    environment: 'Development',
    application: 'Payment-Gateway',
    category: 'Idle / Zombie Instance',
    is_waste: true,
    daily_cost: 89.20,
    cpu_utilization: 1.2,
    memory_utilization: 14.5,
    runtime_hours: 720.0,
    counterfactual: {
      current_daily_cost: 89.20,
      current_monthly_cost: 2676.00,
      counterfactual_daily_cost: 0.00,
      counterfactual_monthly_cost: 0.00,
      potential_avoidable_daily: 89.20,
      potential_avoidable_monthly: 2676.00,
      percentage_savings: 100.0,
      scenario_description: 'Auto-stop during off-hours or terminate unneeded idle development instance.',
      disclaimer: 'Advisory counterfactual estimate based on 14-day zero-traffic evidence.'
    },
    confidence: {
      score: 96.5,
      confidence_level: 'High',
      positive_factors: ['CPU utilization < 2% for 14 days', 'Zero network I/O activity', 'Off-hours 24/7 runtime'],
      negative_factors: ['Associated with active dev deployment tag']
    },
    recommendation: {
      resource_id: 'i-09823abc4567def89',
      category: 'Idle / Zombie Instance',
      confidence_score: 96.5,
      risk_level: 'Low',
      advisory_notice: 'No-ML Rule Signature Match: Zombie instance detected.',
      primary_recommendation: 'Schedule automatic night/weekend shutdown via AWS Instance Scheduler.',
      suggested_actions: [
        'Apply Instance Scheduler tag: Schedule=dev-office-hours',
        'Downsize instance class to t3.medium if required during work hours',
        'Review CloudWatch alarms for CPU utilization'
      ],
      estimated_monthly_savings: 2676.00,
      evidence: ['CPU < 1.5%', 'Disk IOPS = 0', 'Network packets < 100/hr'],
      safety_guideline: 'Verify with dev team before terminating non-prod resource.'
    },
    ai_explanation: {
      source: 'Amazon Bedrock Claude v3',
      model_id: 'anthropic.claude-3-sonnet-20240229-v1:0',
      explanation: 'Instance i-09823abc4567def89 operates in Development environment at $89.20/day with negligible CPU utilization (1.2%). Shutting down during off-hours reclaims $2,676.00/month.',
      structured_data: {}
    }
  },
  {
    resource_id: 'vol-0a1b2c3d4e5f6g7h8',
    service: 'Amazon EBS',
    instance_type: 'gp3 (500 GB)',
    environment: 'Development',
    application: 'Analytics-Batch',
    category: 'Unattached EBS Volume',
    is_waste: true,
    daily_cost: 14.00,
    cpu_utilization: 0.0,
    memory_utilization: 0.0,
    runtime_hours: 720.0,
    counterfactual: {
      current_daily_cost: 14.00,
      current_monthly_cost: 420.00,
      counterfactual_daily_cost: 0.00,
      counterfactual_monthly_cost: 0.00,
      potential_avoidable_daily: 14.00,
      potential_avoidable_monthly: 420.00,
      percentage_savings: 100.0,
      scenario_description: 'Snapshot volume to S3 and delete unattached volume.',
      disclaimer: 'Advisory estimate.'
    },
    confidence: {
      score: 94.0,
      confidence_level: 'High',
      positive_factors: ['Volume state is available (unattached)', 'Zero read/write IOPS over 30 days'],
      negative_factors: []
    },
    recommendation: {
      resource_id: 'vol-0a1b2c3d4e5f6g7h8',
      category: 'Unattached EBS Volume',
      confidence_score: 94.0,
      risk_level: 'Low',
      advisory_notice: 'Unattached EBS volume incurring storage charges.',
      primary_recommendation: 'Create final EBS snapshot and delete volume.',
      suggested_actions: ['Create Snapshot', 'Delete Volume'],
      estimated_monthly_savings: 420.00,
      evidence: ['AttachmentState: available', 'IOPS: 0'],
      safety_guideline: 'Always create snapshot before volume deletion.'
    },
    ai_explanation: {
      source: 'Deterministic Rule Engine',
      model_id: 'costguard-rule-ebs-v1',
      explanation: 'Unattached volume vol-0a1b2c3d4e5f6g7h8 has been detached for 30+ days costing $420.00/month.',
      structured_data: {}
    }
  }
];

function getAuthHeaders(): Record<string, string> {
  if (typeof window === 'undefined') return {};
  const token = window.localStorage.getItem('costguard_jwt');
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function fetchWithFallback(endpoint: string, postData?: any) {
  const headers = getAuthHeaders();
  // 1. Try local FastAPI backend first
  try {
    const url = `${LOCAL_API_URL}${endpoint}`;
    const res = postData !== undefined
      ? await axios.post(url, postData, { timeout: 2500, headers })
      : await axios.get(url, { timeout: 2500, headers });
    if (res.data && res.data.status === 'success') return res.data;
  } catch (err: any) {
    if (err?.response?.status === 401 || err?.response?.status === 403) {
      throw err;
    }
  }

  // 2. Try AWS Lambda URL second
  try {
    const url = `${AWS_API_URL}${endpoint}`;
    const res = postData !== undefined
      ? await axios.post(url, postData, { timeout: 2500, headers })
      : await axios.get(url, { timeout: 2500, headers });
    if (res.data && res.data.status === 'success') return res.data;
  } catch (err) {}

  // 3. Fallback Mock Data (Dashboard must NEVER show blank screen)
  if (endpoint === '/summary') {
    return {
      status: 'success',
      kpis: MOCK_KPIS,
      cost_by_service: MOCK_SERVICES,
      cost_by_environment: MOCK_ENVIRONMENTS,
      cost_by_region: [
        { region: 'us-east-1', cost: 54760.0, percentage: 65.0 },
        { region: 'us-west-2', cost: 21060.0, percentage: 25.0 }
      ]
    };
  } else if (endpoint === '/cost-trends') {
    return {
      status: 'success',
      daily_trends: MOCK_DAILY_TRENDS,
      resource_spend: [],
      correlations: { cpu_vs_cost: -0.62, memory_vs_cost: -0.45 }
    };
  } else if (endpoint === '/anomalies') {
    return {
      status: 'success',
      total: MOCK_ANOMALIES.length,
      anomalies: MOCK_ANOMALIES
    };
  } else if (endpoint === '/waste-cases') {
    return {
      status: 'success',
      total: MOCK_WASTE_CASES.length,
      waste_cases: MOCK_WASTE_CASES
    };
  } else if (endpoint === '/hidden-cost') {
    return {
      status: 'success',
      hidden_costs: {
        total_monthly_hidden_cost: 342.0,
        resource_count: 5,
        findings_count: 5,
        items: [
          {
            resource_id: 'vol-0a1b2c3d4e5f6g7h8',
            service: 'Amazon EBS',
            environment: 'PROD',
            hidden_type: 'Idle EBS Volume',
            monthly_cost: 112.0,
            reason: 'EBS volume detached (status: available) for 30 days.',
            recommended_action: 'Take snapshot & delete unattached EBS volume.'
          },
          {
            resource_id: 's3-archive-logs-2025',
            service: 'Amazon S3',
            environment: 'STAGING',
            hidden_type: 'Old S3 Versions',
            monthly_cost: 95.0,
            reason: 'Storage growth +20%/day with 0 read requests.',
            recommended_action: 'Expire old S3 versions or transition to Glacier.'
          },
          {
            resource_id: 'i-0untagged9922',
            service: 'Amazon EC2',
            environment: 'Unknown',
            hidden_type: 'Untagged Resource',
            monthly_cost: 68.0,
            reason: 'Resource tags are missing or Unknown.',
            recommended_action: 'Assign Owner and CostCenter tags.'
          },
          {
            resource_id: 'nat-0crossregion01',
            service: 'Amazon EC2',
            environment: 'PROD',
            hidden_type: 'Cross-Region Data Transfer',
            monthly_cost: 44.0,
            reason: 'High cross-region data transfer charges detected.',
            recommended_action: 'Add VPC Endpoints or co-locate services.'
          },
          {
            resource_id: 'vol-0legacy0022',
            service: 'Amazon EBS',
            environment: 'DEV',
            hidden_type: 'Idle EBS Volume',
            monthly_cost: 23.0,
            reason: 'Orphaned dev block storage with 0 IOPS.',
            recommended_action: 'Delete obsolete volume.'
          }
        ]
      }
    };
  } else if (endpoint === '/forecast') {
    const history = MOCK_DAILY_TRENDS.map(d => ({ date: d.date, actual_cost: d.cost }));
    const lastCost = history[history.length - 1]?.actual_cost || 475;
    const forecast = Array.from({ length: 30 }, (_, idx) => {
      const dt = new Date('2026-09-14');
      dt.setDate(dt.getDate() + idx);
      const pred = Number((lastCost * (1 + 0.004 * (idx + 1))).toFixed(2));
      return {
        date: dt.toISOString().slice(0, 10),
        predicted_cost: pred,
        lower_bound: Number((pred * 0.92).toFixed(2)),
        upper_bound: Number((pred * 1.09).toFixed(2))
      };
    });
    const fcTotal = Number(forecast.reduce((acc, p) => acc + p.predicted_cost, 0).toFixed(2));
    return {
      status: 'success',
      forecast: {
        model_used: 'ARIMA(1,1,1) Offline Fallback',
        history,
        forecast,
        current_30d_total: 13850.0,
        forecast_next_30d_total: fcTotal,
        pct_change: Number((((fcTotal - 13850.0) / 13850.0) * 100).toFixed(1))
      }
    };
  } else if (endpoint === '/alerts') {
    return {
      status: 'success',
      total: 2,
      alerts: [
        {
          alert_id: 'ALT-i-0spike991122',
          resource: 'i-0spike991122',
          service: 'Amazon EC2',
          environment: 'DEV',
          cost_change_pct: 62.4,
          baseline_cost: 45.0,
          current_cost: 92.0,
          cause: "CloudTrail event 'ConfigurationChange' by dev-engineer 2.0h prior.",
          confidence: 92,
          action: 'Stop/Downsize non-prod instance',
          saving: 1410.0,
          severity: 'Critical',
          status: 'Active',
          message_en: '[CostGuard-X Alert] Resource: i-0spike991122 | Cost Change: +62.4% | Confidence: 92%',
          message_ja: '【CostGuard-X】おはようございます。本日のコストアラートです。対象: i-0spike991122 (+62.4%) ご確認をお願いいたします。'
        }
      ]
    };
  } else if (endpoint === '/predictive-alerts') {
    return {
      status: 'success',
      total: 1,
      predictive_alerts: [
        {
          resource_id: 'db-overprov-prod01',
          service: 'RDS',
          environment: 'PRODUCTION',
          model: 'IsolationForest (Additional Layer)',
          predicted_tomorrow_cost: 56.4,
          risk_score: 84.0,
          warning_message: 'Warning: High chance of anomaly tomorrow for RDS (db-overprov-prod01)'
        }
      ]
    };
  } else if (endpoint === '/factory/analyze') {
    return {
      status: 'success',
      factory: {
        summary: {
          total_machine_energy_cost: 15450.0,
          avg_production_cost_per_unit: 0.4512,
          idle_machine_cost: 1518.0,
          machines_monitored: 4,
          anomalies_detected: 2
        },
        machines: [
          { machine_id: 'Machine-01', production_line: 'CNC-Assembly-A', total_energy_cost: 4350.0, avg_daily_energy_cost: 145.0, avg_utilization_pct: 78.0, total_units_produced: 12600, production_cost_per_unit: 0.3452, status: 'Optimal', is_waste: false },
          { machine_id: 'Machine-02', production_line: 'Hydraulic-Press-B', total_energy_cost: 2760.0, avg_daily_energy_cost: 92.0, avg_utilization_pct: 5.5, total_units_produced: 450, production_cost_per_unit: 6.1333, status: 'Idle Resource', is_waste: true },
          { machine_id: 'Machine-03', production_line: 'Robotic-Weld-C', total_energy_cost: 6300.0, avg_daily_energy_cost: 210.0, avg_utilization_pct: 14.0, total_units_produced: 2850, production_cost_per_unit: 2.2105, status: 'Over-provisioning', is_waste: true },
          { machine_id: 'Machine-04', production_line: 'Packaging-Line-D', total_energy_cost: 2040.0, avg_daily_energy_cost: 68.0, avg_utilization_pct: 64.0, total_units_produced: 18300, production_cost_per_unit: 0.1115, status: 'Cost Spike', is_waste: true }
        ],
        anomalies: []
      }
    };
  } else if (endpoint === '/what-if') {
    return {
      status: 'success',
      simulation: {
        total_current_monthly_cost: 3820.10,
        total_counterfactual_monthly_cost: 850.20,
        total_potential_avoidable_monthly: 2969.90,
        overall_percentage_savings: 77.7,
        resources: []
      }
    };
  } else if (endpoint === '/explain') {
    return {
      status: 'success',
      explanation: 'CostGuard-X No-ML Analytical Engine identified $3,820.10 in monthly cloud cost waste. The primary driver is an idle Amazon EC2 instance (i-09823abc4567def89) running 24/7 in Development with under 1.2% CPU utilization, contributing $2,676.00 in avoidable monthly expense.'
    };
  } else if (endpoint === '/explain-v2') {
    const isJp = postData?.language === 'ja';
    return {
      status: 'success',
      explanation_v2: isJp
        ? {
            what: 'EC2 +62% 変動しました（$45.00 → $92.00/日）',
            why: 'CloudTrail監査ログにより、設定変更イベント後にアイドル稼働が継続していることが確認されました。',
            evidence: ['CPU平均稼働率 < 5%', '24時間連続稼働'],
            action: '営業時間外の自動停止またはダウンサイジングをご検討ください。',
            saving: '月額 $1,410.00（約 ¥218,550/月）の削減見込みです。',
            narrative: 'ご報告いたします。EC2コストが+62%増加しております。自動停止により月額¥218,550の削減が可能です。ご確認をお願いいたします。',
            source: 'Deterministic Engine (Fallback)'
          }
        : {
            what: 'EC2 +62% ($45.00 -> $92.00/day)',
            why: "CloudTrail event 'ConfigurationChange' triggered sustained idle compute usage.",
            evidence: ['CPU < 5% over recent 7 days', '24h continuous non-prod runtime'],
            action: 'Stop during off-hours / Downsize instance',
            saving: '$1,410.00/month ($16,920.00/year)',
            narrative: 'EC2 increased +62% ($45 -> $92/day) following a CloudTrail configuration change. Stopping off-hours saves $1,410/month.',
            source: 'Deterministic Engine (Fallback)'
          }
    };
  } else if (endpoint === '/chat') {
    const q = String(postData?.question || '');
    const isJp = postData?.language === 'ja' || /[\u3040-\u30ff\u4e00-\u9fff]/.test(q);
    return {
      status: 'success',
      language: isJp ? 'ja' : 'en',
      source: 'Deterministic Grounded FinOps Engine (Offline)',
      answer: isJp
        ? '先週のコスト増加（+14.2%）の主な要因は、開発環境のEC2アイドル稼働（$2,676/月）および未接続EBSボリュームです。ご確認をお願いいたします。'
        : 'Last week spend rose +14.2% primarily due to idle EC2 instance i-09823abc4567def89 ($89.20/day, <1.2% CPU) and unattached EBS storage. Total avoidable waste is $3,820.10/month.'
    };
  }

  return { status: 'success' };
}

export const api = {
  getSummary: () => fetchWithFallback('/summary'),
  getCostTrends: () => fetchWithFallback('/cost-trends'),
  getAnomalies: (_severity?: string, _service?: string) => fetchWithFallback('/anomalies'),
  getWasteCases: (_category?: string) => fetchWithFallback('/waste-cases'),
  getResourceDetails: (resourceId: string) => fetchWithFallback(`/resource/${encodeURIComponent(resourceId)}`),
  runWhatIf: (customRuntimeHours = 10, customDownsizePct = 40, customStoragePct = 65) =>
    fetchWithFallback('/what-if', {
      custom_runtime_hours: customRuntimeHours,
      custom_downsize_pct: customDownsizePct,
      custom_storage_archival_pct: customStoragePct
    }),
  getExplanation: (payload: any) => fetchWithFallback('/explain', payload),
  getExplanationV2: (payload: any) => fetchWithFallback('/explain-v2', payload),
  getMethodology: () => fetchWithFallback('/methodology'),
  getHiddenCosts: () => fetchWithFallback('/hidden-cost'),
  getForecast: (horizonDays = 30) => fetchWithFallback('/forecast', { horizon_days: horizonDays }),
  getAlerts: () => fetchWithFallback('/alerts'),
  resolveAlert: (alertId: string) => fetchWithFallback(`/alerts/${encodeURIComponent(alertId)}/resolve`, {}),
  snoozeAlert: (alertId: string, hours = 24) => fetchWithFallback(`/alerts/${encodeURIComponent(alertId)}/snooze`, { hours }),
  sendChat: (question: string, language?: string) => fetchWithFallback('/chat', { question, language }),
  getPredictiveAlerts: () => fetchWithFallback('/predictive-alerts'),
  getFactoryAnalysis: () => fetchWithFallback('/factory/analyze'),
  resetToSample: () => fetchWithFallback('/reset-sample', {}),
  uploadFiles: async (formData: FormData) => {
    if (typeof window !== 'undefined') {
      try {
        const uRaw = window.localStorage.getItem('costguard_user');
        if (uRaw && JSON.parse(uRaw)?.role === 'Employee') {
          throw new Error('Owner role required for write/upload/admin operations (Employee role is view-only).');
        }
      } catch (e: any) {
        if (e?.message?.includes('Owner role required')) throw e;
      }
    }

    const headers = { ...getAuthHeaders(), 'Content-Type': 'multipart/form-data' };
    try {
      const res = await axios.post(`${LOCAL_API_URL}/upload`, formData, { timeout: 15000, headers });
      return res.data;
    } catch (err: any) {
      if (err?.response?.data?.detail) {
        throw new Error(err.response.data.detail);
      }
      try {
        const resRemote = await axios.post(`${AWS_API_URL}/upload`, formData, { timeout: 15000, headers });
        return resRemote.data;
      } catch (remoteErr: any) {
        if (remoteErr?.response?.data?.detail) {
          throw new Error(remoteErr.response.data.detail);
        }
        // Offline / Vercel Demo Mode fallback with extension validation
        const costFile = formData.get('cost_file') as File | null;
        const name = (costFile?.name || '').toLowerCase();
        if (!name.endsWith('.csv') && !name.endsWith('.parquet') && !name.endsWith('.xlsx')) {
          throw new Error(`Unsupported file format for '${costFile?.name || 'file'}'. Allowed: .csv, .parquet, .xlsx`);
        }
        let rowsCount = 42;
        if (costFile && name.endsWith('.csv')) {
          const text = await costFile.text();
          const lines = text.split(/\r?\n/).filter((l) => l.trim().length > 0);
          rowsCount = Math.max(1, lines.length - 1);
        }
        return {
          status: 'success',
          data_source: 'vercel-demo-fallback',
          rows_processed: rowsCount,
          anomalies_found: 8,
          waste_found: 6,
          hidden_costs_found: 5
        };
      }
    }
  },
  uploadFromS3: (bucketName: string, key = 'aws_cost_usage.csv', region = 'us-east-1') =>
    fetchWithFallback('/upload-s3', { bucket_name: bucketName, key, region }),
  login: async (username: string, password: string) => {
    // 1. Try local FastAPI JWT auth
    try {
      const res = await axios.post(`${LOCAL_API_URL}/auth/login`, { username, password }, { timeout: 2500 });
      return res.data;
    } catch (err: any) {
      if (err?.response?.status === 401) {
        throw new Error(err.response?.data?.detail || 'Invalid username or password.');
      }
    }

    // 2. Try AWS Lambda JWT auth (if remote API active)
    try {
      if (AWS_API_URL !== LOCAL_API_URL) {
        const resRemote = await axios.post(`${AWS_API_URL}/auth/login`, { username, password }, { timeout: 2500 });
        return resRemote.data;
      }
    } catch (err: any) {
      if (err?.response?.status === 401) {
        throw new Error(err.response?.data?.detail || 'Invalid username or password.');
      }
    }

    // 3. Offline / Vercel Demo Auth Fallback (allows full recruiter testing without local backend)
    const u = username.trim().toLowerCase();
    if (u === 'owner' && password === 'owner123') {
      return {
        status: 'success',
        access_token: 'demo-offline-owner-jwt',
        token_type: 'bearer',
        user: { username: 'owner', role: 'Owner', display_name: 'Company Owner (Full Access • Demo)' }
      };
    }
    if (u === 'employee' && password === 'employee123') {
      return {
        status: 'success',
        access_token: 'demo-offline-employee-jwt',
        token_type: 'bearer',
        user: { username: 'employee', role: 'Employee', display_name: 'FinOps Analyst (View Only • Demo)' }
      };
    }
    throw new Error('Invalid username or password.');
  },
  downloadMonthlyPdf: async () => {
    const headers = getAuthHeaders();
    const res = await axios.get(`${LOCAL_API_URL}/report/pdf`, { responseType: 'blob', timeout: 10000, headers });
    return res.data as Blob;
  }
};
