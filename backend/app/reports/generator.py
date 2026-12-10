"""Daily Report Aggregation, CSV Export, and Branded PDF Generation."""

import csv
from datetime import date, datetime, timedelta, timezone
from io import BytesIO, StringIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.models.db_models import (
    CoolingTowerReading,
    DailyReport,
    OperatorApproval,
    OptimisationResult,
    WaterQualityReading,
)


def build_daily_report(db: Session, target_date: date, user_id: int | None = None) -> DailyReport:
    """Aggregate operational data for target_date and persist a DailyReport record."""
    start_dt = datetime(target_date.year, target_date.month, target_date.day, 0, 0, 0)
    end_dt = start_dt + timedelta(days=1)

    ct_rows = (
        db.query(CoolingTowerReading)
        .filter(CoolingTowerReading.timestamp >= start_dt, CoolingTowerReading.timestamp < end_dt)
        .all()
    )
    if not ct_rows:
        # Fallback to latest available reading window if target_date has no entries yet
        ct_rows = db.query(CoolingTowerReading).order_by(CoolingTowerReading.timestamp.desc()).limit(1).all()

    wq_rows = (
        db.query(WaterQualityReading)
        .filter(WaterQualityReading.timestamp >= start_dt, WaterQualityReading.timestamp < end_dt)
        .all()
    )
    if not wq_rows:
        wq_rows = db.query(WaterQualityReading).order_by(WaterQualityReading.timestamp.desc()).limit(6).all()

    opt_rows = (
        db.query(OptimisationResult)
        .filter(OptimisationResult.created_at >= start_dt, OptimisationResult.created_at < end_dt)
        .all()
    )
    if not opt_rows:
        opt_rows = db.query(OptimisationResult).order_by(OptimisationResult.created_at.desc()).limit(3).all()

    freshwater = sum(r.freshwater_input_l for r in ct_rows) / max(len(ct_rows), 1)
    recycled = sum(r.recycled_water_l for r in ct_rows) / max(len(ct_rows), 1)
    total_water = freshwater + recycled
    evaporation = sum(r.evaporation_loss_l for r in ct_rows) / max(len(ct_rows), 1)
    blowdown = sum(r.blowdown_volume_l for r in ct_rows) / max(len(ct_rows), 1)
    cost = sum(r.operating_cost_inr for r in ct_rows) / max(len(ct_rows), 1)

    avg_ph = sum(r.ph for r in wq_rows) / max(len(wq_rows), 1) if wq_rows else 7.3
    avg_tds = sum(r.tds_ppm for r in wq_rows) / max(len(wq_rows), 1) if wq_rows else 780.0
    avg_ec = sum(r.ec_us_cm for r in wq_rows) / max(len(wq_rows), 1) if wq_rows else 1210.0
    avg_temp = sum(r.temperature_c for r in wq_rows) / max(len(wq_rows), 1) if wq_rows else 28.4

    approved_count = sum(1 for o in opt_rows if o.approval_status == "approved")
    rejected_count = sum(1 for o in opt_rows if o.approval_status == "rejected")

    approvals = (
        db.query(OperatorApproval)
        .order_by(OperatorApproval.decided_at.desc())
        .limit(10)
        .all()
    )

    code = f"RPT-{target_date.strftime('%Y%m%d')}-{datetime.now(timezone.utc).strftime('%H%M%S')}"
    summary_payload = {
        "data_label": "DEMO ENVIRONMENT | SIMULATED DATA",
        "reuse_share_pct": round((recycled / max(total_water, 1.0)) * 100.0, 2),
        "latest_optimisations": [
            {
                "code": o.recommendation_code,
                "reuse_l": o.recommended_reuse_l,
                "freshwater_l": o.recommended_freshwater_l,
                "blowdown_l": o.recommended_blowdown_l,
                "cost_inr": o.estimated_total_cost_inr,
                "quality_status": o.water_quality_status,
                "approval_status": o.approval_status,
            }
            for o in opt_rows[:5]
        ],
        "operator_decisions": [
            {
                "optimisation_id": a.optimisation_result_id,
                "decision": a.decision,
                "operator": a.operator_username,
                "reason": a.rejection_reason,
                "decided_at": a.decided_at.isoformat(),
            }
            for a in approvals[:5]
        ],
    }

    report = DailyReport(
        report_code=code,
        report_date=target_date,
        generated_by_user_id=user_id,
        total_water_consumption_l=round(total_water, 2),
        freshwater_usage_l=round(freshwater, 2),
        recycled_water_usage_l=round(recycled, 2),
        evaporation_loss_l=round(evaporation, 2),
        blowdown_volume_l=round(blowdown, 2),
        avg_ph=round(avg_ph, 2),
        avg_tds_ppm=round(avg_tds, 1),
        avg_ec_us_cm=round(avg_ec, 1),
        avg_temp_c=round(avg_temp, 1),
        total_operating_cost_inr=round(cost, 2),
        optimisation_runs_count=len(opt_rows),
        approved_count=approved_count,
        rejected_count=rejected_count,
        summary_json=summary_payload,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def export_report_csv(report: DailyReport) -> bytes:
    """Serialize DailyReport into UTF-8 CSV bytes."""
    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(["AquaOpt Daily Operational Report", "DEMO ENVIRONMENT | SIMULATED DATA"])
    writer.writerow(["Report Code", report.report_code])
    writer.writerow(["Report Date", report.report_date.isoformat()])
    writer.writerow(["Generated At (UTC)", report.created_at.isoformat()])
    writer.writerow([])
    writer.writerow(["Metric", "Value", "Unit"])
    writer.writerow(["Total Water Consumption", report.total_water_consumption_l, "L/day"])
    writer.writerow(["Freshwater Usage", report.freshwater_usage_l, "L/day"])
    writer.writerow(["Recycled Water Usage", report.recycled_water_usage_l, "L/day"])
    writer.writerow(["Evaporation Loss", report.evaporation_loss_l, "L/day"])
    writer.writerow(["Blowdown Volume", report.blowdown_volume_l, "L/day"])
    writer.writerow(["Average pH", report.avg_ph, "pH"])
    writer.writerow(["Average TDS", report.avg_tds_ppm, "ppm"])
    writer.writerow(["Average EC", report.avg_ec_us_cm, "uS/cm"])
    writer.writerow(["Average Temperature", report.avg_temp_c, "C"])
    writer.writerow(["Total Operating Cost", report.total_operating_cost_inr, "INR/day"])
    writer.writerow(["Optimisation Runs", report.optimisation_runs_count, "count"])
    writer.writerow(["Approved Decisions", report.approved_count, "count"])
    writer.writerow(["Rejected Decisions", report.rejected_count, "count"])

    opts = (report.summary_json or {}).get("latest_optimisations", [])
    if opts:
        writer.writerow([])
        writer.writerow(["Optimisation Code", "Reuse (L)", "Freshwater (L)", "Blowdown (L)", "Cost (INR)", "Quality", "Approval"])
        for o in opts:
            writer.writerow([
                o.get("code"),
                o.get("reuse_l"),
                o.get("freshwater_l"),
                o.get("blowdown_l"),
                o.get("cost_inr"),
                o.get("quality_status"),
                o.get("approval_status"),
            ])

    return buf.getvalue().encode("utf-8")


def export_report_pdf(report: DailyReport) -> bytes:
    """Generate a cleanly styled enterprise PDF report using ReportLab."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "AquaTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0B1F35"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "AquaSub",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#0875C9"),
        spaceAfter=10,
    )
    banner_style = ParagraphStyle(
        "DemoBanner",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=colors.HexColor("#9A5B00"),
        backColor=colors.HexColor("#FFF6E5"),
        borderPadding=6,
        spaceAfter=12,
    )
    h2_style = ParagraphStyle(
        "AquaH2",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#0B1F35"),
        spaceBefore=10,
        spaceAfter=6,
    )

    elements = [
        Paragraph("AQUAOPT — Daily Water Reuse & Cost Optimisation Report", title_style),
        Paragraph("Optimise Water. Protect Reliability. Enable Sustainable Cooling.", subtitle_style),
        Paragraph(
            f"<b>DEMO ENVIRONMENT | SIMULATED DATA</b> &nbsp;|&nbsp; Report Code: {report.report_code} &nbsp;|&nbsp; Date: {report.report_date.isoformat()}",
            banner_style,
        ),
        Paragraph("1. Water Balance & Cost Summary", h2_style),
    ]

    kpi_data = [
        ["Parameter", "Measured / Simulated Value", "Unit"],
        ["Total Water Consumption", f"{report.total_water_consumption_l:,.1f}", "L/day"],
        ["Freshwater Usage", f"{report.freshwater_usage_l:,.1f}", "L/day"],
        ["Recycled Wastewater Usage", f"{report.recycled_water_usage_l:,.1f}", "L/day"],
        ["Evaporation Loss", f"{report.evaporation_loss_l:,.1f}", "L/day"],
        ["Blowdown Volume", f"{report.blowdown_volume_l:,.1f}", "L/day"],
        ["Estimated Operating Cost", f"INR {report.total_operating_cost_inr:,.2f}", "INR/day"],
    ]
    kpi_table = Table(kpi_data, colWidths=[75 * mm, 55 * mm, 35 * mm])
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B1F35")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7FA")]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D4DEE8")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(kpi_table)
    elements.append(Spacer(1, 8))
    elements.append(Paragraph("2. Water Quality & Governance Summary", h2_style))

    wq_data = [
        ["Average pH", f"{report.avg_ph:.2f}", "Average TDS", f"{report.avg_tds_ppm:,.1f} ppm"],
        ["Average Conductivity", f"{report.avg_ec_us_cm:,.1f} uS/cm", "Average Temp", f"{report.avg_temp_c:.1f} C"],
        ["Optimisation Runs", str(report.optimisation_runs_count), "Approved / Rejected", f"{report.approved_count} / {report.rejected_count}"],
    ]
    wq_table = Table(wq_data, colWidths=[40 * mm, 42 * mm, 40 * mm, 43 * mm])
    wq_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EDF3F8")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#EDF3F8")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D4DEE8")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(wq_table)

    opts = (report.summary_json or {}).get("latest_optimisations", [])
    if opts:
        elements.append(Spacer(1, 8))
        elements.append(Paragraph("3. Optimisation Recommendations & Operator Approvals", h2_style))
        opt_rows = [["Code", "Reuse (L)", "Freshwater (L)", "Blowdown (L)", "Cost (INR)", "Quality", "Approval"]]
        for o in opts:
            opt_rows.append(
                [
                    str(o.get("code", "")),
                    f"{float(o.get('reuse_l', 0)):,.0f}",
                    f"{float(o.get('freshwater_l', 0)):,.0f}",
                    f"{float(o.get('blowdown_l', 0)):,.0f}",
                    f"{float(o.get('cost_inr', 0)):,.0f}",
                    str(o.get("quality_status", "")),
                    str(o.get("approval_status", "")).upper(),
                ]
            )
        opt_table = Table(opt_rows, colWidths=[30 * mm, 22 * mm, 24 * mm, 23 * mm, 23 * mm, 20 * mm, 23 * mm])
        opt_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0875C9")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7FA")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D4DEE8")),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elements.append(opt_table)

    elements.append(Spacer(1, 12))
    elements.append(
        Paragraph(
            "Note: Human-in-the-loop architecture active. No autonomous physical valve actuations are executed by AquaOpt.",
            styles["Italic"],
        )
    )

    doc.build(elements)
    return buffer.getvalue()
