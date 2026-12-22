import json
import os
import re
from typing import Any, Dict, List, Optional
from src.utils.logger import get_logger

logger = get_logger("BedrockExplainer")


class BedrockExplainer:
    def __init__(
        self,
        enabled: bool = False,
        region: str = "us-east-1",
        model_id: str = "anthropic.claude-3-haiku-20240307-v1:0",
    ):
        self.enabled = enabled or os.getenv("ENABLE_BEDROCK", "false").lower() == "true"
        self.region = region or os.getenv("AWS_REGION", "us-east-1")
        self.model_id = model_id or os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")
        self._boto_client = None

        if self.enabled:
            try:
                import boto3
                self._boto_client = boto3.client("bedrock-runtime", region_name=self.region)
                logger.info(f"Amazon Bedrock client initialized using model '{self.model_id}'.")
            except Exception as e:
                logger.warning(f"Could not initialize Amazon Bedrock client: {e}. Falling back to deterministic generator.")
                self.enabled = False

    @staticmethod
    def _is_japanese(text_or_lang: str) -> bool:
        if not text_or_lang:
            return False
        low = text_or_lang.lower().strip()
        if low in ("ja", "jp", "japanese", "日本語"):
            return True
        return bool(re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", text_or_lang))

    def generate_explanation(self, structured_result: Dict[str, Any], language: str = "en") -> Dict[str, Any]:
        """Converts a structured analytical result into a grounded business explanation."""
        is_jp = self._is_japanese(language)
        if self.enabled and self._boto_client:
            try:
                explanation_text = self._call_bedrock_api(structured_result, is_jp=is_jp)
                return {
                    "source": "Amazon Bedrock",
                    "model_id": self.model_id,
                    "explanation": explanation_text,
                    "structured_data": structured_result,
                }
            except Exception as err:
                logger.error(f"Bedrock invocation failed: {err}. Using deterministic fallback.")

        fallback_text = self._generate_deterministic_explanation(structured_result, is_jp=is_jp)
        return {
            "source": "Deterministic Analytical Engine (Fallback)",
            "model_id": "CostGuard-X Deterministic v1.0",
            "explanation": fallback_text,
            "structured_data": structured_result,
        }

    def generate_explanation_v2(
        self,
        structured_result: Dict[str, Any],
        temporal_event: Optional[Dict[str, Any]] = None,
        anomaly_record: Optional[Dict[str, Any]] = None,
        language: str = "en",
    ) -> Dict[str, Any]:
        """Structured Root-Cause Explainer v2 returning {what, why, evidence, action, saving}."""
        is_jp = self._is_japanese(language)
        rid = structured_result.get("resource_id", "Unknown")
        srv = structured_result.get("service", "AWS Service")
        cat = structured_result.get("category", "Cost Anomaly")
        curr_c = float(structured_result.get("current_daily_cost", 0.0))
        sav_m = float(structured_result.get("estimated_monthly_savings", 0.0))
        ev_list = structured_result.get("evidence", [])

        base_c = float(anomaly_record.get("baseline_cost", curr_c)) if anomaly_record else curr_c
        pct_diff = ((curr_c - base_c) / base_c * 100.0) if base_c > 0 else 0.0

        if base_c > 0 and abs(pct_diff) >= 5.0:
            what_en = f"{srv} ({rid}) {pct_diff:+.0f}% (${base_c:.2f} -> ${curr_c:.2f}/day) — {cat}"
            what_jp = f"{srv} ({rid}) が {pct_diff:+.0f}% 変動しました（${base_c:.2f} → ${curr_c:.2f}/日、分類: {cat}）。"
        else:
            what_en = f"{srv} ({rid}) flagged as {cat} costing ${curr_c:.2f}/day"
            what_jp = f"{srv} ({rid}) が「{cat}」として検知されました（現在コスト: ${curr_c:.2f}/日）。"

        if temporal_event:
            u = temporal_event.get("user_or_role", "Unknown User")
            ev_name = temporal_event.get("event_name", "ConfigChange")
            hrs = temporal_event.get("hours_difference", 0)
            why_en = f"CloudTrail audit log shows '{ev_name}' executed by '{u}' {abs(float(hrs)):.1f} hours prior to cost shift."
            why_jp = f"CloudTrail監査ログにより、コスト変動の約{abs(float(hrs)):.1f}時間前にユーザー「{u}」が「{ev_name}」を実行したことが原因と特定されました。"
        else:
            why_en = ev_list[0] if ev_list else "Sustained low operational utilization compared to daily billing spend."
            why_jp = "稼働率に対して日次コストが過大に推移しており、継続的なアイドル状態または過剰プロビジョニングが確認されています。"

        if "Idle" in cat or "Non-production" in cat:
            action_en = "Stop during off-hours / apply automated business-hours schedule"
            action_jp = "営業時間外の自動停止スケジュールを適用してください。"
        elif "Storage" in cat or "S3" in cat:
            action_en = "Move stale objects to S3 Glacier or prune unattached EBS volumes"
            action_jp = "古いデータをS3 Glacierへ移行、または未接続EBSボリュームを削除してください。"
        elif "Over-provisioning" in cat:
            action_en = "Downsize instance family by 1 tier"
            action_jp = "インスタンスタイプを1段階下位へダウンサイジングしてください。"
        else:
            action_en = "Inspect recent configuration changes and right-size capacity"
            action_jp = "直近の設定変更を確認し、リソース構成の適正化をご検討ください。"

        saving_en = f"${sav_m:.2f}/month (${sav_m * 12:.2f}/year)"
        saving_jp = f"月間 ${sav_m:.2f}（約 ¥{int(sav_m * 155):,}/月）の削減見込みです。"

        v2_payload = {
            "what": what_jp if is_jp else what_en,
            "why": why_jp if is_jp else why_en,
            "evidence": ev_list if ev_list else ["Statistical MAD Z-Score deviation confirmed."],
            "action": action_jp if is_jp else action_en,
            "saving": saving_jp if is_jp else saving_en,
            "estimated_monthly_savings": round(sav_m, 2),
        }

        if self.enabled and self._boto_client:
            try:
                narrative = self._call_bedrock_v2(v2_payload, is_jp=is_jp)
                return {**v2_payload, "narrative": narrative, "source": "Amazon Bedrock", "model_id": self.model_id}
            except Exception as err:
                logger.warning(f"Bedrock v2 failed ({err}); returning deterministic structured output.")

        narrative_det = (
            f"ご報告いたします。{v2_payload['what']} {v2_payload['why']} {v2_payload['action']} {v2_payload['saving']} ご確認をお願いいたします。"
            if is_jp
            else f"{what_en}. Root Cause: {why_en} Recommended Action: {action_en}. Estimated Saving: {saving_en}."
        )
        return {
            **v2_payload,
            "narrative": narrative_det,
            "source": "Deterministic Analytical Engine (Fallback)",
            "model_id": "CostGuard-X Deterministic v2.0",
        }

    def answer_chat_question(
        self,
        question: str,
        context_data: Dict[str, Any],
        language: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Grounded FinOps Chatbot answering in English or polite Japanese Keigo."""
        is_jp = self._is_japanese(language or "") or self._is_japanese(question)

        kpis = context_data.get("summary_kpis", {})
        waste_cases = [w for w in context_data.get("waste_cases", []) if w.get("is_waste")]
        anomalies = context_data.get("anomalies", [])
        hidden = context_data.get("hidden_costs", {})
        events = context_data.get("temporal_events", [])

        grounded_context = {
            "summary_kpis": kpis,
            "top_waste_cases": [
                {
                    "resource_id": w.get("resource_id"),
                    "service": w.get("service"),
                    "category": w.get("category"),
                    "daily_cost": w.get("daily_cost"),
                    "monthly_savings": w.get("counterfactual", {}).get("potential_avoidable_monthly"),
                    "confidence": w.get("confidence", {}).get("score"),
                }
                for w in waste_cases[:5]
            ],
            "top_anomalies": anomalies[:5],
            "hidden_costs_summary": {
                "total_monthly_hidden_cost": hidden.get("total_monthly_hidden_cost", 0.0),
                "resource_count": hidden.get("resource_count", 0),
            },
            "temporal_events": events[:5],
        }

        if self.enabled and self._boto_client:
            try:
                lang_instr = (
                    "Explain in polite business Japanese Keigo for manager report, use です/ます, end with ご確認をお願いいたします."
                    if is_jp
                    else "Answer concisely in clear English using ONLY the JSON facts provided."
                )
                prompt = f"{lang_instr}\nQuestion: {question}\nGrounded JSON:\n{json.dumps(grounded_context, default=str)}\nAnswer:"
                body = json.dumps({
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 350,
                    "messages": [{"role": "user", "content": prompt}],
                })
                resp = self._boto_client.invoke_model(modelId=self.model_id, body=body)
                ans = json.loads(resp.get("body").read())["content"][0]["text"].strip()
                return {"answer": ans, "language": "ja" if is_jp else "en", "source": "Amazon Bedrock", "grounded_context": grounded_context}
            except Exception as exc:
                logger.warning(f"Bedrock chat fallback triggered: {exc}")

        # Grounded Deterministic Chatbot Answer
        q_low = question.lower()
        total_spend = kpis.get("total_spend", 0.0)
        avoidable = kpis.get("total_avoidable_monthly_spend", 0.0)
        pct_7d = kpis.get("spend_pct_change_7d", 0.0)
        top_w = waste_cases[0] if waste_cases else None
        top_ev = events[0] if events else None

        if is_jp:
            if "なぜ" in question or "増加" in question or "原因" in question or "why" in q_low or "increase" in q_low:
                cause_txt = top_ev.get("correlation_statement", "") if top_ev else "一部リソースでのアイドル稼働および設定変更"
                ans = (
                    f"直近7日間のコスト変動率は {pct_7d:+.1f}% です。主な要因として「{cause_txt}」が確認されております。"
                    f"現在、月間約 ${avoidable:.2f}（約 ¥{int(avoidable * 155):,}）の削減余地が検知されております。ご確認をお願いいたします。"
                )
            elif top_w:
                rid = top_w.get("resource_id")
                sav = top_w.get("counterfactual", {}).get("potential_avoidable_monthly", 0.0)
                ans = (
                    f"現在の総クラウド支出は ${total_spend:,.2f}、削減可能見込み額は月額 ${avoidable:,.2f}（約 ¥{int(avoidable * 155):,}）です。"
                    f"最優先の無駄リソースは「{rid}」（月額削減見込み ${sav:.2f}）でございます。ご確認をお願いいたします。"
                )
            else:
                ans = f"現在の総支出は ${total_spend:,.2f}、検知された異常件数は {len(anomalies)} 件です。ご確認をお願いいたします。"
        else:
            if "why" in q_low or "increase" in q_low or "spike" in q_low or "cost" in q_low:
                ev_part = top_ev.get("correlation_statement") if top_ev else (
                    f"Primary waste driver is {top_w.get('resource_id')} ({top_w.get('category')})." if top_w else "No major spike event recorded."
                )
                ans = (
                    f"Recent 7-day spend changed by {pct_7d:+.1f}% (60-day total: ${total_spend:,.2f}). "
                    f"{ev_part} Total avoidable monthly waste identified is ${avoidable:,.2f}/month across {len(waste_cases)} waste cases."
                )
            elif "save" in q_low or "waste" in q_low or "reduce" in q_low or "hidden" in q_low:
                hid_tot = hidden.get("total_monthly_hidden_cost", 0.0)
                top_str = (
                    f"Top opportunity: {top_w['resource_id']} ({top_w['category']}) saving ${top_w['counterfactual']['potential_avoidable_monthly']:.2f}/mo."
                    if top_w
                    else ""
                )
                ans = f"CostGuard-X identified ${avoidable:,.2f}/month in avoidable waste and ${hid_tot:,.2f}/month in hidden costs. {top_str}"
            else:
                ans = (
                    f"Summary from CostGuard-X: Total Spend ${total_spend:,.2f}, {len(anomalies)} statistical anomalies, "
                    f"{len(waste_cases)} verified waste cases, and ${avoidable:,.2f}/month in projected savings."
                )

        return {
            "answer": ans,
            "language": "ja" if is_jp else "en",
            "source": "Deterministic Grounded FinOps Engine",
            "grounded_context": grounded_context,
        }

    def _generate_deterministic_explanation(self, data: Dict[str, Any], is_jp: bool = False) -> str:
        rid = data.get("resource_id", "Unknown")
        srv = data.get("service", "AWS Service")
        cat = data.get("category", "Cost Anomaly")
        env = data.get("environment", "Unknown")
        conf = data.get("confidence_score", 80)
        curr_c = data.get("current_daily_cost", 0.0)
        sav_m = data.get("estimated_monthly_savings", 0.0)
        ev_list = data.get("evidence", [])
        ev_str = " ".join(ev_list) if ev_list else "Utilization and cost data deviated from baseline."

        if is_jp:
            return (
                f"ご報告いたします。CostGuard-Xの統計分析により、{env}環境のリソース「{rid}」（{srv}）において"
                f"「{cat}」が信頼度{conf}%で検知されました。現在の日次コストは${curr_c:.2f}でございますが、"
                f"最適化施策を実施することで月額約${sav_m:.2f}（約¥{int(sav_m * 155):,}）のコスト削減が見込まれます。"
                f"ご確認をお願いいたします。"
            )

        if cat == "Idle Resource":
            return (
                f"CostGuard-X identified development instance '{rid}' ({srv}) as an Idle Resource case with "
                f"{conf}% confidence. The resource generates ${curr_c:.2f}/day in cloud spend while exhibiting minimal CPU utilization "
                f"and running continuously in the '{env}' environment. {ev_str} Based on counterfactual analysis, "
                f"approximately ${sav_m:.2f}/month may be avoidable by scheduling automated shutdown outside operating hours."
            )
        elif cat == "Over-provisioning":
            return (
                f"CostGuard-X detected Over-provisioning on '{rid}' ({srv}) with {conf}% confidence. "
                f"The resource capacity is significantly oversized for its workload load ({ev_str}). "
                f"Right-sizing this instance family could save an estimated ${sav_m:.2f}/month without impacting performance."
            )
        elif cat == "Non-production Waste":
            return (
                f"CostGuard-X flagged Non-production Waste on resource '{rid}' in the '{env}' environment. "
                f"{ev_str} Shutting down non-production resources on evenings and weekends presents an estimated "
                f"avoidable cost of ${sav_m:.2f}/month."
            )
        elif cat == "Abnormal Storage Growth":
            return (
                f"CostGuard-X detected Abnormal Storage Growth on '{rid}' ({srv}). "
                f"{ev_str} Implementing lifecycle archival policies or removing stale snapshots could avoid "
                f"an estimated ${sav_m:.2f}/month."
            )
        elif cat == "Legitimate Growth":
            return (
                f"CostGuard-X evaluated resource '{rid}' ({srv}) and confirmed Legitimate Business Growth ({conf}% confidence). "
                f"{ev_str} Cost increases are directly aligned with proportional application traffic growth. No waste remediation is required."
            )
        else:
            return (
                f"CostGuard-X analyzed resource '{rid}' ({srv}) and detected a '{cat}' pattern with {conf}% confidence. "
                f"{ev_str} Estimated potential monthly avoidable cost is ${sav_m:.2f}."
            )

    def _call_bedrock_api(self, data: Dict[str, Any], is_jp: bool = False) -> str:
        instruction = (
            "Explain in polite business Japanese Keigo for manager report, use です/ます, end with ご確認をお願いいたします. Do NOT invent numbers."
            if is_jp
            else "You are a Cloud FinOps expert explaining an AWS cost anomaly to a business manager. Do NOT invent any numbers outside the JSON payload. Summarize in 3 clear sentences."
        )
        prompt = f"{instruction}\n\nJSON Input:\n{json.dumps(data, indent=2)}\n\nExplanation:"
        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 300,
            "messages": [{"role": "user", "content": prompt}],
        })
        response = self._boto_client.invoke_model(modelId=self.model_id, body=body)
        response_body = json.loads(response.get("body").read())
        return response_body["content"][0]["text"].strip()

    def _call_bedrock_v2(self, v2_data: Dict[str, Any], is_jp: bool = False) -> str:
        instruction = (
            "Explain in polite business Japanese Keigo for manager report, use です/ます, end with ご確認をお願いいたします. Use only provided JSON."
            if is_jp
            else "Write a crisp 2-sentence root-cause executive summary using only the provided JSON fields."
        )
        prompt = f"{instruction}\n\nJSON:\n{json.dumps(v2_data, ensure_ascii=False)}\n\nSummary:"
        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 250,
            "messages": [{"role": "user", "content": prompt}],
        })
        response = self._boto_client.invoke_model(modelId=self.model_id, body=body)
        return json.loads(response.get("body").read())["content"][0]["text"].strip()
