import pandas as pd
import numpy as np
from typing import List, Dict, Any
from src.utils.logger import get_logger
from src.utils.config_loader import load_waste_rules

logger = get_logger("WasteFingerprintEngine")

class WasteFingerprintEngine:
    def __init__(self, config_dir: str = "config"):
        self.rules_cfg = load_waste_rules(config_dir).get("rules", [])

    def analyze_resource_waste(self, df_features: pd.DataFrame, df_anomalies: pd.DataFrame = None) -> pd.DataFrame:
        logger.info("Evaluating rule-based waste fingerprints...")
        waste_cases = []
        
        # Analyze grouped per resource over recent period
        for rid, group in df_features.groupby("resource_id"):
            g = group.copy().sort_values(by="timestamp")
            recent = g.tail(7) # Focus on recent 7 days
            
            avg_cpu = float(recent["cpu_utilization"].mean()) if "cpu_utilization" in recent.columns else 0.0
            avg_mem = float(recent["memory_utilization"].mean()) if "memory_utilization" in recent.columns else 0.0
            avg_runtime = float(recent["runtime_hours"].mean()) if "runtime_hours" in recent.columns else 24.0
            recent_daily_cost = float(recent["cost"].mean())
            storage_growth = float(recent["storage_growth_pct"].mean()) if "storage_growth_pct" in recent.columns else 0.0
            request_growth = float(recent["request_growth_pct"].mean()) if "request_growth_pct" in recent.columns else 0.0
            pct_change = float(recent["cost_pct_change"].mean()) if "cost_pct_change" in recent.columns else 0.0
            
            srv = recent["service"].iloc[-1] if "service" in recent.columns else "Unknown"
            env = str(recent["environment"].iloc[-1]).lower() if "environment" in recent.columns else "unknown"
            inst_type = recent["resource_type"].iloc[-1] if "resource_type" in recent.columns else "Unknown"
            app_name = recent["application"].iloc[-1] if "application" in recent.columns else "Unknown"
            
            matched_rule = None
            category = None
            is_waste = True
            evidence = []
            
            # 1. Rule: Idle Resource
            if avg_cpu < 10.0 and avg_runtime >= 18.0 and recent_daily_cost >= 1.0:
                matched_rule = "RULE_IDLE_01"
                category = "Idle Resource"
                is_waste = True
                evidence.append(f"Average CPU utilization remained at {avg_cpu:.1f}% (< 10%).")
                evidence.append(f"Resource operated continuously for {avg_runtime:.1f} hours/day.")
                evidence.append(f"Generated average daily spend of ${recent_daily_cost:.2f}/day.")

            # 2. Rule: Over-provisioning
            elif avg_cpu < 20.0 and avg_mem < 25.0 and recent_daily_cost >= 5.0 and ("large" in inst_type.lower() or "xlarge" in inst_type.lower()):
                matched_rule = "RULE_OVERPROV_01"
                category = "Over-provisioning"
                is_waste = True
                evidence.append(f"Instance size '{inst_type}' is high-capacity but utilization is low.")
                evidence.append(f"CPU average is {avg_cpu:.1f}% and Memory average is {avg_mem:.1f}%.")
                evidence.append(f"Daily cost of ${recent_daily_cost:.2f} is substantial for low load.")

            # 3. Rule: Non-production Waste
            elif env in ["dev", "development", "test", "staging"] and avg_runtime >= 20.0 and avg_cpu < 15.0:
                matched_rule = "RULE_NONPROD_01"
                category = "Non-production Waste"
                is_waste = True
                evidence.append(f"Environment is '{env.upper()}' but resource runs 24/7 ({avg_runtime:.1f} hrs/day).")
                evidence.append(f"CPU utilization averaged only {avg_cpu:.1f}%.")
                evidence.append(f"Unnecessary continuous weekend and off-hours runtime detected.")

            # 4. Rule: Abnormal Storage Growth
            elif storage_growth > 15.0 and request_growth < 5.0 and recent_daily_cost >= 2.0:
                matched_rule = "RULE_STORAGE_01"
                category = "Abnormal Storage Growth"
                is_waste = True
                evidence.append(f"Storage capacity grew rapidly by +{storage_growth:.1f}%/day.")
                evidence.append(f"User request activity grew by only +{request_growth:.1f}%.")
                evidence.append(f"Disproportionate storage growth driving costs up to ${recent_daily_cost:.2f}/day.")

            # 5. Rule: Legitimate Growth
            elif pct_change >= 20.0 and request_growth >= 20.0 and avg_cpu >= 40.0:
                matched_rule = "RULE_LEGIT_01"
                category = "Legitimate Growth"
                is_waste = False
                evidence.append(f"Cost increased by +{pct_change:.1f}%, but request volume grew by +{request_growth:.1f}%.")
                evidence.append(f"CPU load is healthy at {avg_cpu:.1f}%.")
                evidence.append(f"Spend growth directly supports active application usage growth.")

            # 6. Rule: Sudden Cost Spike
            elif pct_change >= 50.0 and recent_daily_cost >= 10.0:
                matched_rule = "RULE_SPIKE_01"
                category = "Cost Spike"
                is_waste = True
                evidence.append(f"Sudden daily cost increase of +{pct_change:.1f}%.")
                evidence.append(f"Cost jumped to ${recent_daily_cost:.2f}/day without matching CPU/request growth.")

            # 7. Hidden Cost Rule: Old S3 Versions
            elif "s3" in srv.lower() and storage_growth > 15.0 and (
                float(recent["request_count"].sum()) == 0.0 if "request_count" in recent.columns else request_growth <= 0.0
            ):
                matched_rule = "RULE_HIDDEN_S3_01"
                category = "Old S3 Versions"
                is_waste = True
                evidence.append(f"S3 storage grew +{storage_growth:.1f}%/day while request count remained 0.")
                evidence.append("Stale object versions likely accumulating without lifecycle expiration.")

            # 8. Hidden Cost Rule: Idle EBS Volume
            elif "ebs" in srv.lower() and (
                (str(recent["status"].iloc[-1]).lower() == "available" if "status" in recent.columns else False)
                or (avg_cpu == 0.0 and (float(recent["network_in"].mean()) == 0.0 if "network_in" in recent.columns else True))
            ) and recent_daily_cost >= 0.2:
                matched_rule = "RULE_HIDDEN_EBS_01"
                category = "Idle EBS Volume"
                is_waste = True
                evidence.append("EBS volume appears unattached ('available') or has zero compute/network attachment.")
                evidence.append(f"Silently billing ${recent_daily_cost:.2f}/day (${recent_daily_cost * 30:.2f}/mo).")

            # 9. Hidden Cost Rule: Cross-Region Data Transfer
            elif (
                "transfer" in str(recent["usage_type"].iloc[-1]).lower() if "usage_type" in recent.columns else False
            ) or (float(recent["transfer_cost"].mean()) >= 5.0 if "transfer_cost" in recent.columns else False):
                matched_rule = "RULE_HIDDEN_XFER_01"
                category = "Cross-Region Data Transfer"
                is_waste = True
                evidence.append("High cross-region or egress data transfer charges detected.")
                evidence.append("Consider VPC endpoints or co-locating chatty services in the same AZ/region.")

            # 10. Hidden Cost Rule: Untagged Resource
            elif ("tags" in recent.columns and str(recent["tags"].iloc[-1]).strip() in ("", "Unknown", "nan", "None")) or (
                env in ("unknown", "", "nan")
            ):
                matched_rule = "RULE_HIDDEN_TAG_01"
                category = "Untagged Resource"
                is_waste = True
                evidence.append("Resource lacks mandatory FinOps ownership/environment tags ('Unknown' or missing).")
                evidence.append("Untagged assets create blind spots in departmental cost attribution.")

            if category is not None:
                waste_cases.append({
                    "resource_id": rid,
                    "service": srv,
                    "instance_type": inst_type,
                    "environment": env.upper(),
                    "application": app_name,
                    "category": category,
                    "rule_id": matched_rule,
                    "is_waste": is_waste,
                    "daily_cost": round(recent_daily_cost, 2),
                    "cpu_utilization": round(avg_cpu, 1),
                    "memory_utilization": round(avg_mem, 1),
                    "runtime_hours": round(avg_runtime, 1),
                    "evidence": evidence
                })

        df_waste = pd.DataFrame(waste_cases)
        logger.info(f"Waste Fingerprinting analysis complete. Categorized {len(df_waste)} cases.")
        return df_waste

    def find_hidden_costs(self, df_features: pd.DataFrame) -> Dict[str, Any]:
        """
        Evaluates all 4 Hidden Cost Finder rules independently so every hidden cost
        (Untagged Resource, Idle EBS Volume, Old S3 Versions, Cross-Region Data Transfer)
        is surfaced with monthly cost and recommended FinOps action.
        """
        if df_features is None or df_features.empty:
            return {"total_monthly_hidden_cost": 0.0, "resource_count": 0, "items": []}

        items: List[Dict[str, Any]] = []
        for rid, group in df_features.groupby("resource_id"):
            g = group.copy().sort_values(by="timestamp")
            recent = g.tail(7)
            srv = str(recent["service"].iloc[-1]) if "service" in recent.columns else "Unknown"
            env = str(recent["environment"].iloc[-1]) if "environment" in recent.columns else "Unknown"
            daily_cost = float(recent["cost"].mean()) if "cost" in recent.columns else 0.0
            monthly_cost = round(daily_cost * 30.0, 2)
            storage_growth = float(recent["storage_growth_pct"].mean()) if "storage_growth_pct" in recent.columns else 0.0
            req_sum = float(recent["request_count"].sum()) if "request_count" in recent.columns else 0.0
            usage_type = str(recent["usage_type"].iloc[-1]).lower() if "usage_type" in recent.columns else ""
            status_val = str(recent["status"].iloc[-1]).lower() if "status" in recent.columns else ""
            tags_val = str(recent["tags"].iloc[-1]).strip() if "tags" in recent.columns else ""
            transfer_c = float(recent["transfer_cost"].mean()) if "transfer_cost" in recent.columns else 0.0
            avg_cpu = float(recent["cpu_utilization"].mean()) if "cpu_utilization" in recent.columns else 0.0

            # Rule 1: Untagged Resource
            if (
                ("tags" in recent.columns and tags_val in ("", "Unknown", "nan", "None"))
                or env.strip() in ("", "Unknown", "unknown", "nan", "None")
            ):
                items.append({
                    "resource_id": rid,
                    "service": srv,
                    "environment": env,
                    "hidden_type": "Untagged Resource",
                    "monthly_cost": monthly_cost,
                    "reason": "Missing or 'Unknown' FinOps cost-allocation tags.",
                    "recommended_action": "Apply Owner, Environment, and CostCenter tags via AWS Tag Editor."
                })

            # Rule 2: Idle EBS Volume
            if "ebs" in srv.lower() and (
                status_val == "available" or (avg_cpu == 0.0 and daily_cost > 0.0)
            ):
                items.append({
                    "resource_id": rid,
                    "service": srv,
                    "environment": env,
                    "hidden_type": "Idle EBS Volume",
                    "monthly_cost": monthly_cost,
                    "reason": "EBS volume is detached ('available') or unused while incurring GB-Mo fees.",
                    "recommended_action": "Take a final snapshot and delete unattached EBS volume."
                })

            # Rule 3: Old S3 Versions
            if "s3" in srv.lower() and storage_growth > 15.0 and req_sum == 0.0:
                items.append({
                    "resource_id": rid,
                    "service": srv,
                    "environment": env,
                    "hidden_type": "Old S3 Versions",
                    "monthly_cost": monthly_cost,
                    "reason": f"Storage grew +{storage_growth:.1f}%/day with 0 read/get requests.",
                    "recommended_action": "Add S3 Lifecycle policy to expire noncurrent versions or move to Glacier."
                })

            # Rule 4: Cross-Region Data Transfer
            if "transfer" in usage_type or "datatransfer" in usage_type or transfer_c >= 5.0:
                items.append({
                    "resource_id": rid,
                    "service": srv,
                    "environment": env,
                    "hidden_type": "Cross-Region Data Transfer",
                    "monthly_cost": round(max(monthly_cost, transfer_c * 30.0), 2),
                    "reason": "Elevated cross-region / data transfer charges detected.",
                    "recommended_action": "Use VPC Gateway Endpoints or co-locate services within a single region."
                })

        unique_resources = len({item["resource_id"] for item in items})
        total_monthly = round(sum(item["monthly_cost"] for item in items), 2)
        return {
            "total_monthly_hidden_cost": total_monthly,
            "resource_count": unique_resources,
            "findings_count": len(items),
            "items": items
        }
