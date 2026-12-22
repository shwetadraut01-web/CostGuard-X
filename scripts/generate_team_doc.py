import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

def create_document():
    doc = docx.Document()
    
    # Page setup
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    # Document Header
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_title = p_title.add_run("CostGuard-X: Project Task Distribution & Role Allocation")
    run_title.font.name = 'Calibri'
    run_title.font.size = Pt(22)
    run_title.font.bold = True
    run_title.font.color.rgb = RGBColor(10, 102, 194) # Corporate Blue

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_sub = p_sub.add_run("Comprehensive 4-Member Academic & Technical Role Allocation Guide\nProject: Targeted AWS Cloud Cost Waste Intelligence Engine (Pure Statistics / No-ML)")
    run_sub.font.name = 'Calibri'
    run_sub.font.size = Pt(11)
    run_sub.font.italic = True
    run_sub.font.color.rgb = RGBColor(71, 85, 105)

    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    # Overview Section
    h1 = doc.add_heading("1. Executive Project Summary & Team Distribution Matrix", level=1)
    h1.style.font.color.rgb = RGBColor(15, 23, 42)

    doc.add_paragraph(
        "CostGuard-X is an enterprise-grade AWS FinOps cost intelligence engine that eliminates hidden cloud waste "
        "using rigorous, transparent time-series data science (pure statistics, NO black-box ML). To ensure equal academic "
        "weight and balanced technical contribution, each team member is assigned a core Data Science concept, a specific "
        "portion of the codebase, explicit presentation points, and defined viva/interview questions."
    )

    # Summary Table
    table = doc.add_table(rows=5, cols=5)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = 'Table Grid'

    headers = ["Member Name", "Assigned Role", "Primary Data Science Concept", "Key Source Files", "UI Modules Owned"]
    for col_idx, text in enumerate(headers):
        cell = table.cell(0, col_idx)
        cell.text = text
        set_cell_background(cell, "0A66C2")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.font.bold = True
            r.font.color.rgb = RGBColor(255, 255, 255)
            r.font.name = 'Calibri'
            r.font.size = Pt(9.5)

    row_data = [
        ("Shweta", "Lead System Architect & Pipeline Orchestrator", "End-to-End Pipeline, Feature Engineering & Multi-Factor Confidence Scoring", "pipeline.py, feature_engineer.py, score_matrix.py, data_loader.py", "Executive Dashboard, B2B Enterprise View"),
        ("Shreya", "Statistical Data Scientist (Anomaly Engine)", "Robust Time-Series Statistics: 7-Day Moving Avg, Standard Z-Score & Robust MAD Z-Score", "statistical_detector.py, data_cleaner.py, cost_analytics.py", "Anomaly Center, Cost Explorer"),
        ("Mrunali", "FinOps Quantitative Analyst (Waste & Simulation)", "Deterministic Waste Fingerprinting & Counterfactual Scenario Simulation Modeling", "fingerprint_engine.py, simulator.py, evidence_engine.py, advisory_engine.py", "Waste Intelligence, What-If Simulator, Resource Inspector"),
        ("Tejas", "Research Lead, Data Validation & Grounded Reporting", "Data Schema Validation, Temporal Event Cross-Correlation & Grounded LLM Reporting (Literature Review & Research Gap)", "schema_validator.py, cost_attributor.py, bedrock_explainer.py, generate_synthetic_data.py", "AI Explanation Layer, Methodology & Formulas")
    ]

    for row_idx, data in enumerate(row_data, start=1):
        bg = "F8FAFC" if row_idx % 2 == 1 else "FFFFFF"
        for col_idx, val in enumerate(data):
            cell = table.cell(row_idx, col_idx)
            cell.text = val
            set_cell_background(cell, bg)
            p = cell.paragraphs[0]
            for r in p.runs:
                r.font.name = 'Calibri'
                r.font.size = Pt(9)
                if col_idx == 0:
                    r.font.bold = True

    doc.add_paragraph().paragraph_format.space_after = Pt(14)

    # Detailed Member Sections
    members = [
        {
            "name": "Member 1: Shweta",
            "title": "Lead System Architect & Data Pipeline Orchestrator",
            "color": "0A66C2",
            "summary": "As the creator of the end-to-end workflow, Shweta owns the system architecture, the end-to-end data pipeline execution, feature engineering, and the multi-factor weighted confidence scoring matrix.",
            "ds_concepts": [
                "Feature Engineering: Transforming raw AWS CUR billing rows and CloudWatch telemetry into derived ratios (CPU utilization ratios, daily runtime hours, storage bloat rates, cost change ratios).",
                "End-to-End Pipeline Orchestration: Ingestion -> Cleaning -> Feature Extraction -> Anomaly Evaluation -> Waste Fingerprinting -> Counterfactual Simulation.",
                "Multi-Factor Weighted Confidence Matrix: Multi-criteria decision analysis (MCDA) generating a composite 0-100 confidence score based on severity, duration of under-utilization, and signal consistency."
            ],
            "code_files": [
                "src/pipeline.py - Master pipeline orchestrator connecting all data transformation and analytical modules.",
                "src/features/feature_engineer.py - Vectorized feature extraction computing rolling metrics, percentage changes, and utilization ratios.",
                "src/confidence/score_matrix.py - Multi-factor scoring algorithms evaluating confidence weights across anomaly records.",
                "src/ingestion/data_loader.py - Decoupled data ingestion layer loading CUR, CloudWatch metrics, metadata, and audit events."
            ],
            "ui_pages": "Executive Dashboard (KPI cards, spending trendline, service distribution donut chart) and B2B Enterprise View (localization, invoice readiness, trust badges).",
            "presentation_points": [
                "Explain the overarching high-level architectural pipeline and how raw AWS data flows through each stage.",
                "Walk through feature engineering: Why raw metrics like raw CPU counts are insufficient without derived ratios.",
                "Demonstrate how the 0-100 confidence score prevents false positives by requiring multiple concurring signals."
            ],
            "viva_questions": [
                "Q: Why did you design the pipeline with an IAM Read-Only boundary? Ans: To ensure zero blast radius; CostGuard-X is purely advisory and cannot accidentally terminate live production workloads.",
                "Q: How does the master pipeline coordinate between anomaly detection and waste fingerprinting? Ans: It executes statistical anomaly detection in parallel with waste fingerprinting, then combines their results into a unified analytical dataframe."
            ]
        },
        {
            "name": "Member 2: Shreya",
            "title": "Statistical Data Scientist — Anomaly Detection Core",
            "color": "059669",
            "summary": "Shreya owns the mathematical heart of the project: time-series signal processing, standard deviations, and robust non-parametric statistical anomaly detection.",
            "ds_concepts": [
                "Time-Series Signal Processing: Calculating 7-day rolling window moving average baselines to capture underlying spending trends.",
                "Parametric vs. Non-Parametric Statistics: Contrasting Gaussian assumptions against heavy right-tailed cloud billing distributions.",
                "Robust Outlier Detection via Median Absolute Deviation (MAD Z-Score): The robust equation Robust Z = 0.6745 * (X - Median) / MAD, which replaces sensitive mean/variance with outlier-resistant median dispersion.",
                "Data Cleaning & Normalization: Handling zero-cost entries, imputing missing telemetry values, and standardizing currency distributions."
            ],
            "code_files": [
                "src/anomaly/statistical_detector.py - Implements Moving Average deviations, Standard Z-Score, and Robust MAD Z-Score logic.",
                "src/cleaning/data_cleaner.py - Cleans raw CUR line items, formats datetime timestamps, handles null values and zeroes.",
                "src/analytics/cost_analytics.py - Aggregates spending across time windows, services, and environments."
            ],
            "ui_pages": "Anomaly Center (Severity filters, MAD Z-score table, baseline vs current cost comparisons) and Cost Explorer (daily spend breakdown and cumulative spend curves).",
            "presentation_points": [
                "Explain the mathematical flaw of standard Z-Score in cloud billing (extreme spikes distort the mean and standard deviation).",
                "Derive and explain the MAD Robust Z-Score equation and why the 0.6745 scale factor is applied (normal consistency factor).",
                "Explain the severity classification thresholds: Warning (MAD Z >= 2.5) vs Critical (MAD Z >= 3.5)."
            ],
            "viva_questions": [
                "Q: Why not use an unsupervised Machine Learning model like Isolation Forest or Autoencoders? Ans: Machine learning models act as black boxes without clear mathematical auditability and frequently flag legitimate seasonal spikes (e.g., Black Friday) as anomalies.",
                "Q: What does the 0.6745 multiplier in the MAD equation represent? Ans: It scales the median absolute deviation to be asymptotically consistent with the standard deviation of a normal distribution."
            ]
        },
        {
            "name": "Member 3: Mrunali",
            "title": "FinOps Quantitative Analyst — Waste Fingerprinting & Simulation",
            "color": "D97706",
            "summary": "Mrunali owns the translation of statistical anomalies into business waste classifications and the counterfactual mathematical simulation engine that projects financial dollar savings.",
            "ds_concepts": [
                "Deterministic Rule-Based Fingerprinting: Formal classification matrices mapping multi-dimensional telemetry (CPU, disk I/O, network throughput) to 5 waste archetypes.",
                "Counterfactual Financial Modeling: Formulating 'What-If' mathematical scenarios: Avoidable Spend = (Current Cost - Counterfactual Cost) * 30.",
                "Differential Parameterized Modeling: Simulating the non-linear impact of parameter changes (non-prod operating hours 4-24h, instance downsizing 10-70%, storage tiering 20-85%).",
                "Temporal Evidence Synthesis: Assembling chronological audit evidence for each flagged resource."
            ],
            "code_files": [
                "src/waste/fingerprint_engine.py - Categorizes waste into Idle, Over-provisioned, Non-prod waste, Storage bloat, and Sudden spikes.",
                "src/counterfactual/simulator.py - Executes the What-If simulation formulas and calculates per-resource avoidable spend.",
                "src/temporal/evidence_engine.py - Generates verifiable, bulleted analytical evidence trails for each waste case.",
                "src/recommendations/advisory_engine.py - Maps identified waste to specific, non-destructive advisory recommendations."
            ],
            "ui_pages": "Waste Intelligence (Waste case cards with confidence badges and evidence), What-If Simulator (interactive slider controls and savings projections), and Resource Inspector (deep-dive forensic metrics).",
            "presentation_points": [
                "Walk through the 5 core waste fingerprint rules (e.g., EC2 CPU < 2% with zero network traffic vs detached EBS volumes).",
                "Explain how the counterfactual simulation formula works and how real-time sliders calculate monthly and annualized ROI.",
                "Highlight the 'ESTIMATE ONLY' financial safety disclosure ensuring full enterprise compliance."
            ],
            "viva_questions": [
                "Q: How do you mathematically differentiate between an idle server and an over-provisioned server? Ans: An idle server exhibits near-zero activity (<2% CPU, zero network I/O) 24/7; an over-provisioned server handles regular traffic but has excessive headroom (e.g., <8% CPU on an expensive multi-core db.r5.2xlarge).",
                "Q: How does the counterfactual simulator calculate non-production hour savings? Ans: It scales current 24/7 spend by (target_hours / 24) to establish the counterfactual spend, then takes the difference."
            ]
        },
        {
            "name": "Member 4: Tejas",
            "title": "Research Lead — Literature Review, Schema Validation & Grounded Reporting",
            "color": "4F46E5",
            "summary": "Having conducted the Literature Review and Research Gap analysis, Tejas connects academic research to system implementation, data validation schemas, temporal audit cross-correlation, and grounded AI reporting.",
            "ds_concepts": [
                "Literature Review & Research Gap Analysis: Comparative analysis of prior art (AWS Cost Explorer, CloudHealth, Kubecost) vs CostGuard-X.",
                "Data Schema Validation & Contract Enforcement: Validating heterogeneous cloud data contracts using strict Pydantic v2 range bounds.",
                "Temporal Event Cross-Correlation: Proximity window correlation matching CloudTrail audit event timestamps to sudden cost step-changes.",
                "Grounded GenAI Architecture: Eliminating numerical hallucinations by passing only pre-computed mathematical facts into Amazon Bedrock (Claude 3)."
            ],
            "code_files": [
                "src/validation/schema_validator.py - Pydantic models enforcing structural integrity and valid numeric boundaries on all datasets.",
                "src/attribution/cost_attributor.py - Attributes cost anomalies by department, application, environment, and account owner.",
                "src/llm/bedrock_explainer.py - Interfaces with Bedrock/Claude with strict grounding prompts prohibiting numerical computation.",
                "scripts/generate_synthetic_data.py - Generates realistic 60-day enterprise benchmark data modeled after AWS CUR v2.0."
            ],
            "ui_pages": "Executive Report (AI Explanation Layer with JSON payloads and Grounding Guarantee box) and Methodology & Formulas (Academic math documentation and No-ML constraint).",
            "presentation_points": [
                "Present the Research Gap: Why existing commercial tools fail due to high false-positive rates, opacity, and hazardous write scripts.",
                "Explain how CloudTrail audit logs are temporally cross-correlated with cost step-changes to establish root cause causality.",
                "Demonstrate the Grounding Guarantee: The LLM acts solely as a natural-language narrator and is forbidden from computing costs."
            ],
            "viva_questions": [
                "Q: What is the main research gap between existing FinOps tools and CostGuard-X? Ans: Existing tools either offer delayed, un-correlated static reports or use opaque ML models that risk breaking production; CostGuard-X provides deterministic, auditable statistics with an IAM read-only guarantee.",
                "Q: How do you prevent the AI explainer from hallucinating financial numbers? Ans: The LLM receives a structured JSON payload containing all pre-computed mathematical facts; the system prompt explicitly forbids the model from performing calculations."
            ]
        }
    ]

    for m in members:
        doc.add_page_break()
        h = doc.add_heading(m["name"] + " — " + m["title"], level=1)
        h.style.font.color.rgb = RGBColor(10, 102, 194)

        p_desc = doc.add_paragraph()
        run_desc = p_desc.add_run(m["summary"])
        run_desc.font.size = Pt(10.5)

        # Subsection: Data Science Concepts
        h_ds = doc.add_heading("Assigned Data Science Concepts", level=2)
        h_ds.style.font.color.rgb = RGBColor(15, 23, 42)
        for item in m["ds_concepts"]:
            p = doc.add_paragraph(style='List Bullet')
            parts = item.split(":", 1)
            r_bold = p.add_run(parts[0] + ":")
            r_bold.font.bold = True
            if len(parts) > 1:
                p.add_run(parts[1])

        # Subsection: Code & File Ownership
        h_code = doc.add_heading("Assigned Code Files & Ownership", level=2)
        h_code.style.font.color.rgb = RGBColor(15, 23, 42)
        for item in m["code_files"]:
            p = doc.add_paragraph(style='List Bullet')
            parts = item.split(" - ", 1)
            r_bold = p.add_run(parts[0])
            r_bold.font.bold = True
            r_bold.font.name = 'Consolas'
            r_bold.font.size = Pt(9.5)
            if len(parts) > 1:
                p.add_run(" - " + parts[1])

        # Subsection: UI Ownership
        h_ui = doc.add_heading("Frontend Dashboards & UI Modules Owned", level=2)
        h_ui.style.font.color.rgb = RGBColor(15, 23, 42)
        doc.add_paragraph(m["ui_pages"])

        # Subsection: Presentation Points
        h_pres = doc.add_heading("What to Explain in the Project Presentation", level=2)
        h_pres.style.font.color.rgb = RGBColor(15, 23, 42)
        for item in m["presentation_points"]:
            p = doc.add_paragraph(style='List Bullet')
            p.add_run(item)

        # Subsection: Viva & Interview Questions
        h_viva = doc.add_heading("Target Viva / Faculty Interview Questions & Answers", level=2)
        h_viva.style.font.color.rgb = RGBColor(15, 23, 42)
        for item in m["viva_questions"]:
            p = doc.add_paragraph(style='List Bullet')
            parts = item.split(" Ans: ", 1)
            r_q = p.add_run(parts[0] + "\n")
            r_q.font.bold = True
            if len(parts) > 1:
                r_ans = p.add_run("Answer: " + parts[1])
                r_ans.font.italic = True

    # Save document
    output_path = r"C:\Users\hp\.gemini\antigravity\scratch\CostGuard-X\CostGuard_X_Team_Task_Distribution.docx"
    doc.save(output_path)
    print(f"Document successfully created at: {output_path}")

if __name__ == "__main__":
    create_document()
