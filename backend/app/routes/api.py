import os
import shutil
from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from typing import Any, Dict, List, Optional
import pandas as pd

from backend.app.auth import authenticate_user, create_jwt_token, get_current_user, require_owner
from backend.app.models.schemas import (
    ChatRequest,
    ExplainRequest,
    ExplainV2Request,
    FactoryAnalyzeRequest,
    ForecastRequest,
    LoginRequest,
    SnoozeRequest,
    UploadS3Request,
    WhatIfRequest,
)
from backend.app.services.pipeline_service import PipelineService

router = APIRouter(prefix="/api", tags=["CostGuard-X Intelligence API"])

UPLOAD_DIR = os.path.join("data", "uploads")
ALLOWED_EXTENSIONS = {".csv", ".parquet", ".xlsx"}


def _validate_and_save_upload(upload: UploadFile, target_stem: str) -> str:
    ext = os.path.splitext(upload.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}' for {upload.filename}. Allowed: .csv, .parquet, .xlsx",
        )
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    # Remove old files with same stem so DataLoader picks the newly uploaded extension cleanly
    for old_ext in ALLOWED_EXTENSIONS:
        old_path = os.path.join(UPLOAD_DIR, f"{target_stem}{old_ext}")
        if os.path.exists(old_path):
            os.remove(old_path)

    dest_path = os.path.join(UPLOAD_DIR, f"{target_stem}{ext}")
    with open(dest_path, "wb") as f:
        shutil.copyfileobj(upload.file, f)

    # Validate file is readable tabular data
    try:
        if ext == ".parquet":
            df = pd.read_parquet(dest_path)
        elif ext == ".xlsx":
            df = pd.read_excel(dest_path, engine="openpyxl")
        else:
            df = pd.read_csv(dest_path)
        if df.empty:
            raise ValueError("Uploaded file contains 0 rows.")
    except Exception as exc:
        if os.path.exists(dest_path):
            os.remove(dest_path)
        raise HTTPException(status_code=400, detail=f"Invalid {upload.filename} file: {exc}")

    return dest_path


# ------------------------------------------------------------------
# Authentication (JWT + Owner / Employee Roles)
# ------------------------------------------------------------------
@router.post("/auth/login")
def login(req: LoginRequest) -> Dict[str, Any]:
    user = authenticate_user(req.username, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password.")
    token = create_jwt_token(user["username"], user["role"])
    return {
        "status": "success",
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "username": user["username"],
            "role": user["role"],
            "display_name": user["display_name"],
        },
    }


@router.get("/auth/me")
def auth_me(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    return {"status": "success", "user": user}


# ------------------------------------------------------------------
# Core FinOps Endpoints (Protected by JWT / Role-Aware)
# ------------------------------------------------------------------
@router.get("/summary")
def get_summary(_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    data = PipelineService.get_data()
    return {
        "status": "success",
        "data_source": PipelineService._active_data_dir,
        "kpis": data["summary_kpis"],
        "cost_by_service": data["cost_by_service"],
        "cost_by_environment": data["cost_by_environment"],
        "cost_by_region": data["cost_by_region"],
    }


@router.get("/cost-trends")
def get_cost_trends(_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    data = PipelineService.get_data()
    return {
        "status": "success",
        "daily_trends": data["daily_trends"],
        "resource_spend": data["resource_spend"],
        "correlations": data["correlations"],
    }


@router.get("/anomalies")
def get_anomalies(
    severity: Optional[str] = None,
    service: Optional[str] = None,
    _user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    data = PipelineService.get_data()
    anomalies = data["anomalies"]
    if severity:
        anomalies = [a for a in anomalies if a.get("severity", "").lower() == severity.lower()]
    if service:
        anomalies = [a for a in anomalies if a.get("service", "").lower() == service.lower()]
    return {"status": "success", "total": len(anomalies), "anomalies": anomalies}


@router.get("/waste-cases")
def get_waste_cases(
    category: Optional[str] = None,
    _user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    data = PipelineService.get_data()
    waste_cases = data["waste_cases"]
    if category:
        waste_cases = [w for w in waste_cases if w.get("category", "").lower() == category.lower()]
    return {"status": "success", "total": len(waste_cases), "waste_cases": waste_cases}


@router.get("/resource/{resource_id}")
def get_resource_details(
    resource_id: str,
    _user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    data = PipelineService.get_data()
    waste_match = next((w for w in data["waste_cases"] if w["resource_id"] == resource_id), None)
    res_anomalies = [a for a in data["anomalies"] if a["resource_id"] == resource_id]
    res_events = [e for e in data["temporal_events"] if e["resource_id"] == resource_id]
    if not waste_match and not res_anomalies:
        res_spend = [r for r in data["resource_spend"] if r["resource_id"] == resource_id]
        if not res_spend:
            raise HTTPException(status_code=404, detail=f"Resource '{resource_id}' not found.")
    return {
        "status": "success",
        "resource_id": resource_id,
        "waste_details": waste_match,
        "anomalies": res_anomalies,
        "temporal_events": res_events,
    }


@router.post("/what-if")
def post_what_if(
    req: WhatIfRequest,
    _user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    sim_res = PipelineService.run_what_if(
        runtime_h=req.custom_runtime_hours,
        downsize_pct=req.custom_downsize_pct,
        storage_pct=req.custom_storage_archival_pct,
    )
    return {"status": "success", "simulation": sim_res}


@router.post("/explain")
def post_explain(
    req: ExplainRequest,
    _user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    explanation = PipelineService.explain_result(req.model_dump())
    return {"status": "success", "ai_explanation": explanation}


@router.post("/explain-v2")
def post_explain_v2(
    req: ExplainV2Request,
    _user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    explanation = PipelineService.explain_result_v2(req.model_dump())
    return {"status": "success", "explanation_v2": explanation}


@router.get("/methodology")
def get_methodology(_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    return {
        "status": "success",
        "title": "CostGuard-X Statistical & FinOps Analytical Methodology",
        "constraint": "STRICT NO-MACHINE-LEARNING. Built using classical time-series statistics and explainable rule matrices.",
        "statistical_methods": {
            "moving_average": "7-day rolling window mean calculation to establish non-linear spend baseline.",
            "standard_z_score": "Z = (X - μ) / σ measuring standard deviations from historical baseline mean.",
            "robust_mad_z_score": "Robust Z = 0.6745 * (X - Median) / MAD where MAD = Median(|X - Median|), immune to outlier skew.",
            "percentage_change": "% Δ = ((Cost_t - Cost_t-1) / Cost_t-1) * 100 detecting sudden step-changes.",
        },
        "waste_fingerprints": [
            "Idle Resource: CPU < 10%, Runtime >= 18h/day, Cost >= $1.0/day.",
            "Over-provisioning: CPU < 20%, Memory < 25%, Instance size = large/xlarge, Cost >= $5.0/day.",
            "Non-production Waste: Env in (Dev, Test, Staging), Runtime >= 20h/day, CPU < 15%.",
            "Abnormal Storage Growth: Storage growth > 15%/day without request growth.",
            "Hidden Costs: Untagged Resource, Idle EBS Volume, Old S3 Versions, Cross-Region Data Transfer.",
            "Legitimate Growth: Cost ↑ + Requests ↑ + CPU >= 40% (Confirmed non-waste).",
        ],
        "counterfactual_analysis": "Mathematical scenario projection calculating current spend vs. hypothetical optimized schedule/sizing.",
        "confidence_scoring": "Explainable 0-100 score matrix aggregating statistical anomaly strength, utilization, environment risk, and counter-evidence.",
    }


# ------------------------------------------------------------------
# Feature 1: Drag & Drop Upload + S3 CUR Fetch + Sample Reset
# ------------------------------------------------------------------
@router.post("/upload")
async def upload_aws_files(
    cost_file: UploadFile = File(...),
    metrics_file: Optional[UploadFile] = File(None),
    events_file: Optional[UploadFile] = File(None),
    _owner: Dict[str, Any] = Depends(require_owner),
) -> Dict[str, Any]:
    cost_path = _validate_and_save_upload(cost_file, "aws_cost_usage")
    if metrics_file is not None and metrics_file.filename:
        _validate_and_save_upload(metrics_file, "resource_metrics")
    else:
        # Remove stale uploaded metrics if user uploaded only a new cost file
        for old_ext in ALLOWED_EXTENSIONS:
            stale = os.path.join(UPLOAD_DIR, f"resource_metrics{old_ext}")
            if os.path.exists(stale):
                os.remove(stale)
        # Synthesize neutral metrics matching uploaded cost resource_ids so pipeline runs seamlessly
        ext = os.path.splitext(cost_path)[1].lower()
        df_c = pd.read_parquet(cost_path) if ext == ".parquet" else (
            pd.read_excel(cost_path, engine="openpyxl") if ext == ".xlsx" else pd.read_csv(cost_path)
        )
        if "timestamp" in df_c.columns and "resource_id" in df_c.columns:
            df_synth_m = pd.DataFrame({
                "timestamp": df_c["timestamp"],
                "resource_id": df_c["resource_id"],
                "cpu_utilization": df_c.get("cpu_utilization", 5.0),
                "memory_utilization": df_c.get("memory_utilization", 15.0),
                "runtime_hours": df_c.get("runtime_hours", 24.0),
                "storage_gb": df_c.get("storage_gb", 100.0),
                "request_count": df_c.get("request_count", 0),
            })
            df_synth_m.to_csv(os.path.join(UPLOAD_DIR, "resource_metrics.csv"), index=False)

    if events_file is not None and events_file.filename:
        _validate_and_save_upload(events_file, "aws_events")

    try:
        result = PipelineService.get_data(data_dir=UPLOAD_DIR, force_refresh=True)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Pipeline failed on uploaded data: {exc}")

    ext = os.path.splitext(cost_path)[1].lower()
    df_loaded = pd.read_parquet(cost_path) if ext == ".parquet" else (
        pd.read_excel(cost_path, engine="openpyxl") if ext == ".xlsx" else pd.read_csv(cost_path)
    )

    return {
        "status": "success",
        "data_source": UPLOAD_DIR,
        "rows_processed": int(len(df_loaded)),
        "anomalies_found": int(len(result.get("anomalies", []))),
        "waste_found": int(result.get("summary_kpis", {}).get("total_waste_cases", 0)),
        "hidden_costs_found": int(result.get("hidden_costs", {}).get("findings_count", 0)),
    }


@router.post("/upload-s3")
def upload_from_s3(
    req: UploadS3Request,
    _owner: Dict[str, Any] = Depends(require_owner),
) -> Dict[str, Any]:
    try:
        import boto3
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        ext = os.path.splitext(req.key)[1].lower() or ".csv"
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"Unsupported S3 key format '{ext}'. Allowed: .csv, .parquet, .xlsx")
        s3 = boto3.client("s3", region_name=req.region)
        dest_path = os.path.join(UPLOAD_DIR, f"aws_cost_usage{ext}")
        s3.download_file(req.bucket_name, req.key, dest_path)
        result = PipelineService.get_data(data_dir=UPLOAD_DIR, force_refresh=True)
        return {
            "status": "success",
            "bucket": req.bucket_name,
            "key": req.key,
            "anomalies_found": len(result.get("anomalies", [])),
            "waste_found": result.get("summary_kpis", {}).get("total_waste_cases", 0),
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"S3 fetch failed (check IAM Read-Only credentials & bucket): {exc}")


@router.post("/reset-sample")
def reset_to_sample(_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    result = PipelineService.get_data(data_dir="data/sample", force_refresh=True)
    return {
        "status": "success",
        "data_source": "data/sample",
        "anomalies_found": len(result.get("anomalies", [])),
        "waste_found": result.get("summary_kpis", {}).get("total_waste_cases", 0),
    }


# ------------------------------------------------------------------
# Feature 2, 4, 5, 7, 8, 9, 10, 11 Endpoints
# ------------------------------------------------------------------
@router.get("/hidden-cost")
def get_hidden_cost(_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    return {"status": "success", "hidden_costs": PipelineService.get_hidden_costs()}


@router.post("/forecast")
def post_forecast(
    req: ForecastRequest,
    _user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    fc = PipelineService.run_forecast(horizon_days=req.horizon_days, daily_trends=req.daily_trends)
    return {"status": "success", "forecast": fc}


@router.get("/alerts")
def get_alerts(_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    alerts = PipelineService.get_alerts()
    return {"status": "success", "total": len(alerts), "alerts": alerts}


@router.post("/alerts/{alert_id}/resolve")
def resolve_alert(
    alert_id: str,
    _owner: Dict[str, Any] = Depends(require_owner),
) -> Dict[str, Any]:
    updated = PipelineService.resolve_alert(alert_id)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Alert '{alert_id}' not found.")
    return {"status": "success", "alert": updated}


@router.post("/alerts/{alert_id}/snooze")
def snooze_alert(
    alert_id: str,
    req: SnoozeRequest,
    _owner: Dict[str, Any] = Depends(require_owner),
) -> Dict[str, Any]:
    updated = PipelineService.snooze_alert(alert_id, hours=req.hours)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Alert '{alert_id}' not found.")
    return {"status": "success", "alert": updated}


@router.post("/chat")
def post_chat(
    req: ChatRequest,
    _user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    res = PipelineService.chat(question=req.question, language=req.language, custom_context=req.context)
    return {"status": "success", **res}


@router.get("/predictive-alerts")
def get_predictive_alerts(_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    alerts = PipelineService.get_predictive_alerts()
    return {"status": "success", "total": len(alerts), "predictive_alerts": alerts}


@router.get("/factory/analyze")
def get_factory_demo(_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    return {"status": "success", "factory": PipelineService.run_factory_mode()}


@router.post("/factory/analyze")
def post_factory_analyze(
    req: FactoryAnalyzeRequest,
    _owner: Dict[str, Any] = Depends(require_owner),
) -> Dict[str, Any]:
    return {"status": "success", "factory": PipelineService.run_factory_mode(req.rows)}


@router.get("/report/pdf")
def download_pdf_report(_user: Dict[str, Any] = Depends(get_current_user)) -> Response:
    pdf_bytes = PipelineService.export_monthly_pdf()
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=CostGuard_X_Monthly_Report_JP_EN.pdf"},
    )


@router.post("/backup")
def create_db_backup(_owner: Dict[str, Any] = Depends(require_owner)) -> Dict[str, Any]:
    return {"status": "success", **PipelineService.run_daily_job_and_backup()}
