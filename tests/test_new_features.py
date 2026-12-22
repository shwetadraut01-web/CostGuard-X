import io
import os
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.pipeline_service import PipelineService
from src.forecast_engine import ForecastEngine
from src.waste.fingerprint_engine import WasteFingerprintEngine

client = TestClient(app)


def _get_token(username: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_upload_csv_and_xlsx_and_invalid_format():
    owner_token = _get_token("owner", "owner123")
    headers = {"Authorization": f"Bearer {owner_token}"}

    # 1. Invalid file extension returns 400 cleanly without crashing
    bad = client.post(
        "/api/upload",
        files={"cost_file": ("bad.txt", b"hello", "text/plain")},
        headers=headers,
    )
    assert bad.status_code == 400

    # 2. Valid CSV upload works and saves to data/uploads/
    sample_csv = (
        "timestamp,account_id,region,service,resource_id,resource_type,usage_type,usage_quantity,cost,currency,environment,application\n"
        "2026-09-01T00:00:00Z,123456789012,us-east-1,EC2,i-upload01,t3.large,Hrs,24,15.0,USD,dev,UploadApp\n"
        "2026-09-02T00:00:00Z,123456789012,us-east-1,EC2,i-upload01,t3.large,Hrs,24,15.2,USD,dev,UploadApp\n"
        "2026-09-03T00:00:00Z,123456789012,us-east-1,EC2,i-upload01,t3.large,Hrs,24,95.0,USD,dev,UploadApp\n"
    ).encode("utf-8")

    ok_csv = client.post(
        "/api/upload",
        files={"cost_file": ("aws_cost_usage.csv", sample_csv, "text/csv")},
        headers=headers,
    )
    assert ok_csv.status_code == 200
    body = ok_csv.json()
    assert body["rows_processed"] == 3
    assert body["data_source"] == os.path.join("data", "uploads")
    assert os.path.exists(os.path.join("data", "uploads", "aws_cost_usage.csv"))

    # 3. Valid XLSX upload works
    df_x = pd.read_csv(io.BytesIO(sample_csv))
    buf = io.BytesIO()
    df_x.to_excel(buf, index=False, engine="openpyxl")
    buf.seek(0)
    ok_xlsx = client.post(
        "/api/upload",
        files={"cost_file": ("aws_cost_usage.xlsx", buf.read(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        headers=headers,
    )
    assert ok_xlsx.status_code == 200
    assert ok_xlsx.json()["rows_processed"] == 3

    # Reset back to sample data so subsequent tests use the full 60-day benchmark
    reset_res = client.post("/api/reset-sample", headers=headers)
    assert reset_res.status_code == 200


def test_hidden_cost_finder_endpoint_and_rules():
    engine = WasteFingerprintEngine()
    df = pd.DataFrame([
        {
            "resource_id": "vol-unattached01",
            "timestamp": "2026-09-01",
            "service": "EBS",
            "environment": "prod",
            "cost": 4.0,
            "status": "available",
            "cpu_utilization": 0.0,
            "storage_growth_pct": 0.0,
            "request_count": 0,
            "usage_type": "EBS:VolumeUsage",
            "tags": "env=prod",
            "transfer_cost": 0.0,
        },
        {
            "resource_id": "s3-oldversions01",
            "timestamp": "2026-09-01",
            "service": "S3",
            "environment": "staging",
            "cost": 3.0,
            "status": "active",
            "cpu_utilization": 0.0,
            "storage_growth_pct": 25.0,
            "request_count": 0,
            "usage_type": "TimedStorage",
            "tags": "Unknown",
            "transfer_cost": 8.0,
        },
    ])
    hc = engine.find_hidden_costs(df)
    types = {item["hidden_type"] for item in hc["items"]}
    assert "Idle EBS Volume" in types
    assert "Old S3 Versions" in types
    assert "Untagged Resource" in types
    assert "Cross-Region Data Transfer" in types

    res = client.get("/api/hidden-cost")
    assert res.status_code == 200
    assert "hidden_costs" in res.json()


def test_forecast_30_days():
    trends = [{"date": f"2026-08-{(i % 28) + 1:02d}", "cost": 200.0 + i * 2.0} for i in range(25)]
    fc = ForecastEngine.forecast_next_30_days(trends, horizon_days=30)
    assert len(fc["forecast"]) == 30
    assert fc["forecast_next_30d_total"] > 0

    res = client.post("/api/forecast", json={"horizon_days": 30})
    assert res.status_code == 200
    assert len(res.json()["forecast"]["forecast"]) == 30


def test_explain_v2_chat_predictive_alerts_factory_pdf():
    # Explain v2 (EN + JA Keigo)
    v2_res = client.post("/api/explain-v2", json={
        "resource_id": "i-0spike991122",
        "category": "Cost Spike",
        "service": "EC2",
        "environment": "dev",
        "current_daily_cost": 88.5,
        "confidence_score": 90,
        "estimated_monthly_savings": 1990.0,
        "evidence": ["Spike detected"],
        "language": "ja",
    })
    assert v2_res.status_code == 200
    v2 = v2_res.json()["explanation_v2"]
    assert all(k in v2 for k in ("what", "why", "evidence", "action", "saving"))
    assert "ご確認をお願いいたします" in v2["narrative"]

    # Chat EN + JA
    chat_en = client.post("/api/chat", json={"question": "Why did cost increase last week?"})
    assert chat_en.status_code == 200
    assert len(chat_en.json()["answer"]) > 10

    chat_ja = client.post("/api/chat", json={"question": "先週コストが増えた理由は？"})
    assert chat_ja.status_code == 200
    assert chat_ja.json()["language"] == "ja"

    # Alerts & Predictive & Factory & PDF
    assert client.get("/api/alerts").status_code == 200
    assert client.get("/api/predictive-alerts").status_code == 200

    fac = client.get("/api/factory/analyze")
    assert fac.status_code == 200
    assert fac.json()["factory"]["summary"]["machines_monitored"] == 4

    pdf = client.get("/api/report/pdf")
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")


def test_jwt_rbac_and_strict_auth(monkeypatch):
    # Employee cannot run Owner-only mutation routes
    emp_token = _get_token("employee", "employee123")
    emp_headers = {"Authorization": f"Bearer {emp_token}"}
    assert client.get("/api/summary", headers=emp_headers).status_code == 200
    assert client.post("/api/backup", headers=emp_headers).status_code == 403

    # Invalid token returns 401
    assert client.get("/api/summary", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code == 401

    # With AUTH_REQUIRED=true, missing token returns 401
    monkeypatch.setenv("AUTH_REQUIRED", "true")
    assert client.get("/api/summary").status_code == 401
