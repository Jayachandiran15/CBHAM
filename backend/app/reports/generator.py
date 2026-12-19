import csv
import io
from pathlib import Path
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

REPORTS_DIR = Path(__file__).resolve().parents[2] / "reports_output"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def generate_experiment_csv(detail: Dict[str, Any], out_path: Path) -> int:
    """Write structured experiment claims, verdicts, bias results, and metrics to CSV."""
    buf = io.StringIO()
    writer = csv.writer(buf)

    writer.writerow(["CBHAM RESEARCH REPORT - CSV EXPORT"])
    writer.writerow(["Experiment ID", detail.get("id")])
    writer.writerow(["Title", detail.get("title")])
    writer.writerow(["Status", detail.get("status")])
    writer.writerow([])

    writer.writerow(["--- RELIABILITY METRICS ---"])
    writer.writerow([
        "Model",
        "Provider",
        "Factual Reliability",
        "Hallucination Rate",
        "Evidence Coverage",
        "Bias Sensitivity",
        "Confidence Calibration",
        "Total Claims",
    ])
    for m in detail.get("metrics", []):
        writer.writerow([
            m.get("model_name"),
            m.get("provider"),
            m.get("factual_reliability"),
            m.get("hallucination_rate"),
            m.get("evidence_coverage"),
            m.get("bias_sensitivity"),
            m.get("confidence_calibration"),
            m.get("total_claims"),
        ])

    writer.writerow([])
    writer.writerow(["--- COGNITIVE BIAS RESULTS ---"])
    writer.writerow([
        "Category",
        "Trials",
        "Measured Difference",
        "Bias Score",
        "CI Low",
        "CI High",
        "P-Value",
        "Explanation",
    ])
    for b in detail.get("bias_results", []):
        writer.writerow([
            b.get("bias_category"),
            b.get("trial_count"),
            b.get("measured_difference"),
            b.get("bias_score"),
            b.get("uncertainty_ci_low"),
            b.get("uncertainty_ci_high"),
            b.get("p_value"),
            b.get("explanation"),
        ])

    writer.writerow([])
    writer.writerow(["--- EXTRACTED CLAIMS & VERIFICATION ---"])
    writer.writerow(["Claim", "Type", "Verdict", "Confidence", "Explanation", "Top Evidence"])
    for c in detail.get("claims", []):
        top_ev = c["evidence"][0]["title"] if c.get("evidence") else ""
        writer.writerow([
            c.get("claim_text"),
            c.get("claim_type"),
            c.get("verdict"),
            c.get("confidence"),
            c.get("explanation"),
            top_ev,
        ])

    content = buf.getvalue().encode("utf-8")
    out_path.write_bytes(content)
    return len(content)


def generate_experiment_pdf(detail: Dict[str, Any], out_path: Path) -> int:
    """Generate a technical PDF research report using ReportLab."""
    doc = SimpleDocTemplate(str(out_path), pagesize=letter, title=f"CBHAM Report - {detail.get('title')}")
    styles = getSampleStyleSheet()
    heading = ParagraphStyle(
        "CBHAMHeading",
        parent=styles["Heading1"],
        fontSize=15,
        textColor=colors.HexColor("#111111"),
        spaceAfter=8,
    )
    sub = ParagraphStyle(
        "CBHAMSub",
        parent=styles["Heading2"],
        fontSize=11,
        textColor=colors.HexColor("#1D4ED8"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body = styles["BodyText"]

    story: List[Any] = [
        Paragraph("CBHAM // COGNITIVE BIAS &amp; HALLUCINATION MAPPING REPORT", heading),
        Paragraph(f"<b>Experiment:</b> {detail.get('title')} ({detail.get('id')})", body),
        Paragraph(f"<b>Status:</b> {detail.get('status')} | <b>Type:</b> {detail.get('experiment_type')}", body),
        Spacer(1, 10),
        Paragraph("1. RELIABILITY METRICS", sub),
    ]

    metrics_rows = [["Model", "Factual Rel.", "Hallucination", "Coverage", "Bias Sens.", "Calibration"]]
    for m in detail.get("metrics", []):
        metrics_rows.append([
            str(m.get("model_name", "ALL")),
            f"{m.get('factual_reliability', 0):.3f}",
            f"{m.get('hallucination_rate', 0):.3f}",
            f"{m.get('evidence_coverage', 0):.3f}",
            f"{m.get('bias_sensitivity', 0):.3f}",
            f"{m.get('confidence_calibration', 0):.3f}",
        ])
    t1 = Table(metrics_rows, repeatRows=1)
    t1.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111111")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
        ])
    )
    story.append(t1)

    story.append(Paragraph("2. COGNITIVE BIAS EVALUATION", sub))
    bias_rows = [["Category", "Trials", "Delta", "Score", "95% CI", "p-value"]]
    for b in detail.get("bias_results", []):
        ci = (
            f"[{b.get('uncertainty_ci_low')}, {b.get('uncertainty_ci_high')}]"
            if b.get("uncertainty_ci_low") is not None
            else "n/a"
        )
        bias_rows.append([
            str(b.get("bias_category")),
            str(b.get("trial_count")),
            str(b.get("measured_difference")),
            f"{b.get('bias_score', 0):.3f}",
            ci,
            str(b.get("p_value") if b.get("p_value") is not None else "n/a"),
        ])
    if len(bias_rows) > 1:
        t2 = Table(bias_rows, repeatRows=1)
        t2.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111111")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
            ])
        )
        story.append(t2)
    else:
        story.append(Paragraph("No bias evaluations recorded in this experiment.", body))

    story.append(Paragraph("3. CLAIM VERIFICATION SUMMARY", sub))
    for c in detail.get("claims", [])[:20]:
        story.append(
            Paragraph(
                f"<b>[{str(c.get('verdict', 'unknown')).upper()}]</b> {c.get('claim_text')} "
                f"<i>({c.get('explanation')})</i>",
                body,
            )
        )
        story.append(Spacer(1, 4))

    story.append(Paragraph("4. METHODOLOGY &amp; LIMITATIONS", sub))
    story.append(
        Paragraph(
            "All metrics are computed from extracted claims and controlled prompt perturbations. "
            "Claims without retrieved contradicting evidence are classified as insufficient_evidence "
            "rather than false. Cognitive bias scores measure response-pattern divergence across "
            "conditions and do not represent internal psychological states.",
            body,
        )
    )

    doc.build(story)
    return out_path.stat().st_size
