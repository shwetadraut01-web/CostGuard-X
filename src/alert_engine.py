import json
import os
import smtplib
import threading
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Any, Dict, List, Optional
import urllib.request
from src.utils.logger import get_logger

logger = get_logger("AlertEngine")


class AlertEngine:
    """Real-time FinOps alerting engine with SNS, Email, Slack, and IST/JST daily scheduling."""

    def __init__(self):
        self._alerts: Dict[str, Dict[str, Any]] = {}
        self._scheduler_timer: Optional[threading.Timer] = None

    def evaluate_and_trigger(
        self,
        anomalies: List[Dict[str, Any]],
        waste_cases: List[Dict[str, Any]],
        temporal_events: List[Dict[str, Any]],
        dispatch_external: bool = False,
    ) -> List[Dict[str, Any]]:
        """Trigger alerts when statistical detector flags High/Critical AND Confidence >= 80."""
        waste_by_rid = {w["resource_id"]: w for w in waste_cases}
        event_by_rid = {e["resource_id"]: e for e in temporal_events}

        # Deduplicate to latest high-severity anomaly per resource
        high_anoms: Dict[str, Dict[str, Any]] = {}
        for a in anomalies:
            if str(a.get("severity", "")).lower() in ("high", "critical"):
                high_anoms[a["resource_id"]] = a

        for rid, anom in high_anoms.items():
            waste = waste_by_rid.get(rid)
            if not waste:
                continue
            conf = int(waste.get("confidence", {}).get("score", 0))
            if conf < 80:
                continue

            base_cost = float(anom.get("baseline_cost", 0.0))
            curr_cost = float(anom.get("current_cost", 0.0))
            pct_change = ((curr_cost - base_cost) / base_cost * 100.0) if base_cost > 0 else 0.0
            ev = event_by_rid.get(rid)
            cause = ev.get("correlation_statement") if ev else (
                waste.get("recommendation", {}).get("evidence", ["Sustained statistical cost deviation"])[0]
            )
            action = waste.get("recommendation", {}).get("primary_recommendation", "Review resource sizing")
            saving = float(waste.get("counterfactual", {}).get("potential_avoidable_monthly", 0.0))

            alert_id = f"ALT-{rid}"
            existing = self._alerts.get(alert_id, {})
            status = existing.get("status", "Active")
            snoozed_until = existing.get("snoozed_until")

            alert_obj = {
                "alert_id": alert_id,
                "resource": rid,
                "service": waste.get("service", anom.get("service", "AWS")),
                "environment": waste.get("environment", "PROD"),
                "cost_change_pct": round(pct_change, 1),
                "baseline_cost": round(base_cost, 2),
                "current_cost": round(curr_cost, 2),
                "cause": cause,
                "confidence": conf,
                "action": action,
                "saving": round(saving, 2),
                "severity": "Critical",
                "status": status,
                "snoozed_until": snoozed_until,
                "created_at": existing.get("created_at", datetime.now(timezone.utc).isoformat()),
                "message_en": (
                    f"[CostGuard-X Alert] Resource: {rid} | Cost Change: +{pct_change:.1f}% "
                    f"| Cause: {cause} | Confidence: {conf}% | Action: {action} | Saving: ${saving:.2f}/mo"
                ),
                "message_ja": self.format_japanese_morning_alert(
                    rid=rid,
                    pct_change=pct_change,
                    cause=cause,
                    conf=conf,
                    action=action,
                    saving=saving,
                ),
            }
            self._alerts[alert_id] = alert_obj

            if dispatch_external and status == "Active":
                self._dispatch_notifications(alert_obj)

        return list(self._alerts.values())

    @staticmethod
    def format_japanese_morning_alert(
        rid: str,
        pct_change: float,
        cause: str,
        conf: int,
        action: str,
        saving: float,
    ) -> str:
        return (
            f"【CostGuard-X】おはようございます。本日のコストアラートです。\n"
            f"・対象リソース: {rid}\n"
            f"・コスト変動率: +{pct_change:.1f}%\n"
            f"・推定原因: {cause}\n"
            f"・信頼度スコア: {conf}%\n"
            f"・推奨アクション: {action}\n"
            f"・想定月間削減額: ${saving:.2f} (約¥{int(saving * 155):,})\n"
            f"ご確認をお願いいたします。"
        )

    def _dispatch_notifications(self, alert_obj: Dict[str, Any]) -> None:
        # 1. Optional AWS SNS (requires SNS_TOPIC_ARN env var)
        topic_arn = os.getenv("SNS_TOPIC_ARN")
        if topic_arn:
            try:
                import boto3
                sns = boto3.client("sns", region_name=os.getenv("AWS_REGION", "us-east-1"))
                sns.publish(TopicArn=topic_arn, Subject=f"CostGuard-X Critical Alert: {alert_obj['resource']}", Message=alert_obj["message_en"])
            except Exception as exc:
                logger.warning(f"SNS dispatch skipped/failed: {exc}")

        # 2. Optional Slack Webhook
        slack_url = os.getenv("SLACK_WEBHOOK_URL")
        if slack_url:
            try:
                req = urllib.request.Request(
                    slack_url,
                    data=json.dumps({"text": alert_obj["message_en"]}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
                urllib.request.urlopen(req, timeout=3)
            except Exception as exc:
                logger.warning(f"Slack dispatch skipped/failed: {exc}")

        # 3. Optional SMTP Email
        smtp_host = os.getenv("SMTP_HOST")
        email_to = os.getenv("ALERT_EMAIL_TO")
        if smtp_host and email_to:
            try:
                msg = EmailMessage()
                msg["Subject"] = f"CostGuard-X Alert: {alert_obj['resource']}"
                msg["From"] = os.getenv("SMTP_FROM", "alerts@costguard-x.local")
                msg["To"] = email_to
                msg.set_content(alert_obj["message_en"] + "\n\n---\n\n" + alert_obj["message_ja"])
                with smtplib.SMTP(smtp_host, int(os.getenv("SMTP_PORT", "587")), timeout=5) as server:
                    if os.getenv("SMTP_USER") and os.getenv("SMTP_PASS"):
                        server.starttls()
                        server.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASS"))
                    server.send_message(msg)
            except Exception as exc:
                logger.warning(f"Email dispatch skipped/failed: {exc}")

    def list_alerts(self) -> List[Dict[str, Any]]:
        return list(self._alerts.values())

    def resolve_alert(self, alert_id: str) -> Optional[Dict[str, Any]]:
        if alert_id in self._alerts:
            self._alerts[alert_id]["status"] = "Resolved"
            self._alerts[alert_id]["resolved_at"] = datetime.now(timezone.utc).isoformat()
            return self._alerts[alert_id]
        return None

    def snooze_alert(self, alert_id: str, hours: int = 24) -> Optional[Dict[str, Any]]:
        if alert_id in self._alerts:
            self._alerts[alert_id]["status"] = "Snoozed"
            self._alerts[alert_id]["snoozed_until"] = (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()
            return self._alerts[alert_id]
        return None

    def schedule_daily_ist_pipeline(self, callback) -> Dict[str, str]:
        """Compute next 08:30 AM IST run (09:00 AM IST/JST daily report window) and schedule daemon timer."""
        ist = timezone(timedelta(hours=5, minutes=30))
        now_ist = datetime.now(ist)
        next_run = now_ist.replace(hour=8, minute=30, second=0, microsecond=0)
        if next_run <= now_ist:
            next_run += timedelta(days=1)
        delay_seconds = max(60.0, (next_run - now_ist).total_seconds())

        if self._scheduler_timer:
            self._scheduler_timer.cancel()

        def _runner():
            try:
                callback()
            finally:
                self.schedule_daily_ist_pipeline(callback)

        self._scheduler_timer = threading.Timer(delay_seconds, _runner)
        self._scheduler_timer.daemon = True
        self._scheduler_timer.start()
        return {
            "pipeline_schedule_ist": "08:30 AM IST (Daily)",
            "report_email_schedule_ist": "09:00 AM IST / 09:00 AM JST (Daily)",
            "next_run_ist": next_run.isoformat(),
        }
