# CostGuard-X v2.0 - AWS Cost Anomaly Detection + Hidden Cost Finder + Forecasting + Factory Mode + Japanese Business Reports

[![Live Demo](https://img.shields.io/badge/Live%20Demo-costguard--x.vercel.app-0A66C2?style=for-the-badge&logo=vercel)](https://costguard-x.vercel.app)
[![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.141-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19.2-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![AWS](https://img.shields.io/badge/AWS-Lambda%20%7C%20S3%20%7C%20Bedrock-FF9900?style=for-the-badge&logo=amazonaws&logoColor=white)](https://aws.amazon.com/)
[![Terraform](https://img.shields.io/badge/Terraform-IaC-7B42BC?style=for-the-badge&logo=terraform&logoColor=white)](https://www.terraform.io/)
[![Pytest](https://img.shields.io/badge/Pytest-22%2F22%20Passed%20(17%2F17%20Core)-059669?style=for-the-badge&logo=pytest&logoColor=white)](https://github.com/shwetadraut01-web/CostGuard-X/tree/main/tests)

> **Live B2B SaaS Demo:** [https://costguard-x.vercel.app](https://costguard-x.vercel.app)  
> **Deployment Architecture:** Deployed on Vercel. Backend designed for AWS Lambda + S3 with Terraform. Currently runs on FastAPI locally to save cost - production-ready to deploy with `terraform apply`.

---

## 1. Overview

**CostGuard-X** is an enterprise-grade **Cloud Computing & FinOps Cost Optimization** B2B SaaS platform built for **AWS Cost Anomaly Detection**, **Hidden Cost Discovery**, **30-Day Spend Forecasting**, **Predictive Anomaly Warning**, **Manufacturing Factory Mode**, and **Bilingual Japanese Business Reporting**.

Unlike opaque black-box monitoring tools that misclassify legitimate business traffic surges as waste or execute unsafe write scripts against production servers, CostGuard-X pairs a **deterministic Statistical Analysis core** (**Z-Score**, **Median Absolute Deviation / MAD**, and **7-Day Rolling Moving Average**) with **Explainable AI** (**Amazon Bedrock Claude 3 Haiku** grounded on pre-calculated JSON facts) and an immutable **IAM Read-Only (`ReadOnlyAccess`)** safety boundary.

Built with **Python**, **FastAPI**, **Pandas**, **NumPy**, **React**, **TypeScript**, and **Terraform Infrastructure as Code (IaC)** with automated **CI/CD** testing.

---

## 2. Key Features

- **Deterministic Statistical Anomaly Detection (No-ML Core):** Uses **Python**, **Pandas**, and **NumPy** to compute 7-day rolling baselines, **Standard Z-Score** ($\ge 3.0$), **Robust MAD Z-Score** ($\ge 2.5$ Warning / $\ge 3.5$ Critical), and sudden step-change percentages ($\ge 50\%$) — mathematically immune to promotional traffic outlier skew.
- **Hidden Cost Finder:** Automatically surfaces 4 high-impact hidden cloud leaks: **Untagged Resources**, **Idle EBS Volumes** (`status == available`), **Old S3 Versions** (`storage_growth > 15%` with `0` requests), and **Cross-Region Data Transfer** charges.
- **Drag & Drop Data Ingestion + Amazon S3 Fetch:** Upload `.csv`, `.parquet`, or `.xlsx` AWS CUR billing, CloudWatch metrics, and CloudTrail event files directly via `POST /api/upload`, or pull reports straight from **Amazon S3** (`POST /api/upload-s3`).
- **30-Day Cost Forecasting (`statsmodels` ARIMA):** Forecasts next-month AWS spend using `ARIMA(1,1,1)` over 90-day history with upper/lower 90% confidence intervals (`POST /api/forecast`).
- **Predictive Anomaly Layer (Machine Learning):** Additional `IsolationForest` (**scikit-learn**) layer (`GET /api/predictive-alerts`) providing early-warning next-day risk alerts without replacing the auditable statistical core.
- **Explainable AI Root-Cause Explainer v2 & Grounded Chatbot:** **Amazon Bedrock (Claude 3 Haiku)** with deterministic rule fallback generates `{what, why, evidence, action, saving}` linked to 48-hour **AWS CloudTrail** root-cause correlation and answers natural-language English/Japanese queries (`POST /api/chat`).
- **Counterfactual "What-If" Financial Simulator:** Real-time scenario sliders projecting monthly and annualized ROI for off-hours shutdowns, instance downsizing, and S3 Glacier archival.
- **Real-Time Alert Engine:** Triggers critical alerts when `Critical Anomaly + Confidence >= 80%`, supporting **AWS SNS**, **Email**, and **Slack** webhooks, **Resolve/Snooze** workflows, and daily 8:30 AM IST / 9:00 AM JST scheduling.
- **Factory Mode (Manufacturing Energy Intelligence):** Adapts industrial floor telemetry (`Machine-01`, Energy Cost, Utilization %, Units Produced) onto the same **Data Science** pipeline (`FeatureEngineer -> StatisticalAnomalyDetector -> WasteFingerprintEngine`) to track **Machine Energy Cost**, **Production Cost per Unit**, and **Idle Machine Cost**.
- **Japanese Enterprise Features (`日本語ビジネス対応`):** Full **EN / JP** localization, 8-currency conversion (`USD`, `JPY`, `INR`, `EUR`, `GBP`, `AUD`, `SGD`, `CAD`), Japanese formatting (`¥125,400`, `2026年12月22日`), **Japanese Fiscal Year (`FY2026 Q3`, April 1 – March 31)** toggle, polite **Keigo (`です/ます`)** AI explanations, and bilingual **Monthly PDF Reports** with **Hanko (`印`) approval boxes**.
- **Production Security & Persistence:** **FastAPI + JWT Authentication** (`Owner` full access / `Employee` view-only), **SQLite** snapshot persistence, and **Docker / Docker Compose** containerization.

---

## 3. Tech Stack Table

| Layer | Technologies & Libraries |
| :--- | :--- |
| **Backend & REST API** | Python 3.13, FastAPI, Pydantic v2, Uvicorn, HS256 JWT Auth, SQLite |
| **Data Science & ML** | Pandas, NumPy, SciPy, PyArrow, `statsmodels` (ARIMA), `scikit-learn` (Isolation Forest), OpenPyXL |
| **Explainable AI** | Amazon Bedrock (`anthropic.claude-3-haiku-20240307-v1:0`) with Deterministic Grounded Fallback |
| **Frontend Full Stack** | React 19.2, TypeScript, Vite 8.3, Tailwind CSS 4.3, Plotly.js, Axios, Lucide React |
| **Cloud & Infrastructure** | AWS Lambda, Amazon S3, Amazon API Gateway, AWS IAM (Read-Only), AWS Amplify, Terraform IaC, Vercel, Docker |
| **Testing & CI/CD** | Pytest (22/22 passing; 17/17 core tests), TypeScript Compiler (`tsc -b`), GitHub Actions CI |

---

## 4. System Architecture Diagram

```mermaid
flowchart LR
    A["AWS CUR / Metrics / Events\n(CSV, Parquet, XLSX, S3, Factory)"] --> B["Ingestion & Cleaning\n(DataLoader + DataCleaner + SQLite)"]
    B --> C["Feature Engineering\n(7d Rolling Avg, Ratios, Growth)"]
    C --> D["Statistical Core (No-ML)\nZ-Score & Robust MAD Z-Score"]
    C --> E["Waste & Hidden Cost Engine\n10 Deterministic Rules + 0-100 Score"]
    C --> F["Forecast & ML Layer\nARIMA(1,1,1) + IsolationForest"]
    D --> G["CloudTrail 48h Correlation\n& Counterfactual Simulator"]
    E --> G
    F --> H["FastAPI REST API + JWT RBAC\n(AWS Lambda / Local Uvicorn)"]
    G --> H
    H --> I["Bedrock Claude 3 / Fallback\n(EN & Japanese Keigo + PDF)"]
    H --> J["React 19 + TypeScript UI\n(11 Views, 8 Currencies, Chat)"]
```

---

## 5. How To Run

### Option A: Local Development (Recommended — Zero Cloud Cost)
```bash
# 1. Clone the repository
git clone https://github.com/shwetadraut01-web/CostGuard-X.git
cd CostGuard-X

# 2. Install Python backend dependencies & run test suite
pip install -r requirements.txt
python -m pytest -v

# 3. Start FastAPI Backend (http://localhost:8000/docs)
python -m uvicorn backend.app.main:app --reload --port 8000

# 4. In a second terminal, start React + TypeScript Frontend (http://localhost:5173)
cd frontend
npm install
npm run build
npm run dev
```
*Demo Company Login Credentials:* `owner` / `owner123` (Full Access) or `employee` / `employee123` (View Only).

### Option B: Docker Compose (Full Stack)
```bash
docker compose up --build
```
- **Frontend:** `http://localhost:5173`
- **Backend API & Swagger Docs:** `http://localhost:8000/docs`

### Option C: Production AWS Serverless Deployment (Terraform IaC)
```bash
cd infrastructure/terraform
terraform init
terraform plan
terraform apply
```

---

## 6. API Endpoints Table

| Method | Endpoint | Access Role | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/login` | Public | Authenticate `Owner` / `Employee` and issue HS256 JWT token |
| `GET` | `/api/summary` | Authenticated | Executive KPIs, spend by AWS service, environment, and region |
| `GET` | `/api/cost-trends` | Authenticated | Daily spend timeline, resource breakdown, utilization correlations |
| `GET` | `/api/anomalies` | Authenticated | Statistical anomalies (Standard Z-Score, Robust MAD Z-Score, severity) |
| `GET` | `/api/waste-cases` | Authenticated | Waste cases with 0–100 confidence scores and evidence |
| `GET` | `/api/hidden-cost` | Authenticated | Hidden Cost Finder (Untagged, Idle EBS, Old S3 Versions, Transfer) |
| `POST` | `/api/upload` | Owner | Drag & drop upload (`.csv`, `.parquet`, `.xlsx`) + pipeline re-execution |
| `POST` | `/api/upload-s3` | Owner | Fetch AWS CUR data directly from Amazon S3 via Boto3 (Read-Only) |
| `POST` | `/api/what-if` | Authenticated | Counterfactual financial savings simulation |
| `POST` | `/api/forecast` | Authenticated | 30-day `ARIMA(1,1,1)` expenditure forecast with confidence bounds |
| `GET` | `/api/predictive-alerts` | Authenticated | Next-day predictive anomaly warnings via `IsolationForest` |
| `GET/POST` | `/api/alerts` | Authenticated / Owner | List active alerts; resolve or snooze critical cost alerts |
| `POST` | `/api/explain-v2` | Authenticated | Structured Root-Cause Explainer (`{what, why, evidence, action, saving}`) |
| `POST` | `/api/chat` | Authenticated | Grounded EN/JA FinOps AI Chatbot |
| `GET/POST` | `/api/factory/analyze` | Authenticated / Owner | Manufacturing Factory Mode (Machine Energy Cost & Cost/Unit) |
| `GET` | `/api/report/pdf` | Authenticated | Download bilingual Japanese Keigo + English Monthly PDF with Hanko box |

---

## 7. Test Results & Build Verification

- **Pytest Automated Suite (`python -m pytest -v`):** **22 / 22 Passed** (`17/17` core statistical, cleaning, schema, counterfactual, currency/i18n, and API tests + `5/5` enterprise v2 tests covering CSV/XLSX upload, Hidden Cost rules, ARIMA forecasting, Explain v2, EN/JA chat, Factory Mode, PDF generation, and JWT RBAC).
- **Frontend Production Build (`npm run build`):** `tsc -b && vite build` passed with **0 TypeScript or bundle errors**.

---

## 8. Live Demo Link

- **Production Frontend (Vercel):** [https://costguard-x.vercel.app](https://costguard-x.vercel.app)
- **GitHub Repository:** [https://github.com/shwetadraut01-web/CostGuard-X](https://github.com/shwetadraut01-web/CostGuard-X)

---

## 9. Product Screenshots

> Open [https://costguard-x.vercel.app](https://costguard-x.vercel.app) to interact live with all views (supports automatic offline fallback so dashboards render immediately).

1. **Executive FinOps Dashboard & Hidden Cost Finder:** KPI summary cards, 30-day ARIMA Actual vs. Forecasted spend chart, Hidden Cost breakdown, Japanese Fiscal Year (`FY2026 Q3`) toggle, and Drag & Drop AWS CUR upload modal.
2. **Anomaly Center, Waste Intelligence & What-If Simulator:** MAD Robust Z-Score breakdown, 0–100 confidence matrices, CloudTrail 48h temporal causality, and real-time counterfactual ROI sliders.
3. **Factory Mode & Bilingual Japanese Executive Reporting:** Manufacturing energy cost per unit analytics (`Machine-01`..`Machine-04`), bottom-right EN/JA FinOps chatbot, and downloadable Keigo PDF report with Hanko stamp approval boxes.

---

## 10. Future Scope

- **Multi-Cloud FinOps Ingestion:** Adapters for Microsoft Azure Cost Management and Google Cloud Platform (GCP) BigQuery billing exports.
- **Kubernetes Pod Attribution:** Integration with OpenCost and Prometheus for container-level cost allocation inside Amazon EKS clusters.
- **Automated Anomaly Digest Pipelines:** Scheduled Slack Block Kit and Microsoft Teams adaptive card digests with direct drill-down deep links.
