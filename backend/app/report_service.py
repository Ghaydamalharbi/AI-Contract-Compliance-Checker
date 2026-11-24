from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


def generate_compliance_pdf(report_data: dict) -> bytes:
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=(595, 842),
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=18,
        spaceAfter=20,
    )

    heading_style = styles["Heading2"]
    body_style = styles["BodyText"]

    elements = []

    def add_text(value):
        return Paragraph(
            escape(str(value if value is not None else "N/A")),
            body_style,
        )

    # Report title
    elements.append(
        Paragraph("Contract Compliance Report", title_style)
    )

    # Contract information
    elements.append(Paragraph("Contract Information", heading_style))

    contract = report_data["contract"]

    information = [
        ["Contract ID", str(contract["contract_id"])],
        ["Contract Title", contract["title"]],
        ["Filename", contract["filename"]],
        ["Analysis ID", str(report_data["analysis_id"])],
        ["Analysis Date", str(report_data["analyzed_at"])],
        ["Overall Risk", report_data["overall_risk"]],
    ]

    info_table = Table(
        [[add_text(label), add_text(value)] for label, value in information],
        colWidths=[120, 390],
        hAlign="LEFT",
    )

    info_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.lightgrey),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ])
    )

    elements.append(info_table)
    elements.append(Spacer(1, 20))

    # Risk summary
    elements.append(Paragraph("Risk Summary", heading_style))

    risk_summary = report_data["risk_summary"]

    risk_table = Table(
        [
            ["High", "Medium", "Low"],
            [
                str(risk_summary.get("High", 0)),
                str(risk_summary.get("Medium", 0)),
                str(risk_summary.get("Low", 0)),
            ],
        ],
        colWidths=[170, 170, 170],
    )

    risk_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ])
    )

    elements.append(risk_table)
    elements.append(Spacer(1, 20))

    # Findings and evidence
    elements.append(Paragraph("Compliance Findings", heading_style))

    for finding in report_data["findings"]:
        elements.append(
            Paragraph(
                f"{escape(str(finding['clause']))} "
                f"({escape(str(finding['risk']))} Risk)",
                styles["Heading3"],
            )
        )

        elements.append(
            add_text(f"Rule: {finding['rule_id']}")
        )

        elements.append(
            add_text(f"Status: {finding['status']}")
        )

        elements.append(
            add_text(f"Reason: {finding['reason']}")
        )

        elements.append(
            add_text(f"Evidence: {finding.get('evidence') or 'N/A'}")
        )

        elements.append(Spacer(1, 12))

    # Disclaimer
    elements.append(Spacer(1, 15))
    elements.append(Paragraph("Disclaimer", heading_style))
    elements.append(add_text(report_data["disclaimer"]))

    document.build(elements)

    pdf_content = buffer.getvalue()
    buffer.close()

    return pdf_content