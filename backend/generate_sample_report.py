"""
Generate a sample credit report PDF for demo purposes.
This creates a realistic-looking credit report with negative items
that the audit engine can parse and extract.
"""

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
import os

# Output path
OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_PATH = os.path.join(OUTPUT_DIR, "sample_credit_report.pdf")

def build_pdf():
    doc = SimpleDocTemplate(
        OUTPUT_PATH,
        pagesize=letter,
        topMargin=0.5*inch,
        bottomMargin=0.5*inch,
        leftMargin=0.75*inch,
        rightMargin=0.75*inch,
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        "Title2", parent=styles["Title"],
        fontSize=18, textColor=HexColor("#1a1a2e"),
        spaceAfter=6,
    )
    heading_style = ParagraphStyle(
        "Heading", parent=styles["Heading2"],
        fontSize=13, textColor=HexColor("#16213e"),
        spaceBefore=16, spaceAfter=8,
        borderWidth=0, borderPadding=0,
    )
    subheading_style = ParagraphStyle(
        "SubHead", parent=styles["Heading3"],
        fontSize=11, textColor=HexColor("#0f3460"),
        spaceBefore=10, spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "Body2", parent=styles["Normal"],
        fontSize=9, leading=13,
        textColor=HexColor("#333333"),
    )
    small_style = ParagraphStyle(
        "Small", parent=styles["Normal"],
        fontSize=8, leading=10,
        textColor=HexColor("#666666"),
    )
    center_style = ParagraphStyle(
        "Center", parent=styles["Normal"],
        fontSize=9, alignment=TA_CENTER,
        textColor=HexColor("#666666"),
    )
    negative_style = ParagraphStyle(
        "Negative", parent=styles["Normal"],
        fontSize=9, leading=13,
        textColor=HexColor("#cc0000"),
    )

    elements = []

    # ==========================================
    # HEADER
    # ==========================================
    elements.append(Paragraph("CONSUMER CREDIT REPORT", title_style))
    elements.append(Paragraph("Tri-Bureau Merged Report — Confidential", center_style))
    elements.append(Spacer(1, 8))
    elements.append(HRFlowable(width="100%", thickness=2, color=HexColor("#1a1a2e")))
    elements.append(Spacer(1, 12))

    # Report metadata
    meta_data = [
        ["Report Date:", "April 23, 2026", "Report #:", "CR-2026-04-88721"],
        ["Prepared For:", "Percision Credit Repair", "File Type:", "Tri-Merge"],
        ["Bureaus:", "Equifax • Experian • TransUnion", "Pull Type:", "Soft Inquiry"],
    ]
    meta_table = Table(meta_data, colWidths=[1.2*inch, 2.5*inch, 1*inch, 2.3*inch])
    meta_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("TEXTCOLOR", (0, 0), (0, -1), HexColor("#666666")),
        ("TEXTCOLOR", (2, 0), (2, -1), HexColor("#666666")),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica-Bold"),
        ("FONTNAME", (3, 0), (3, -1), "Helvetica-Bold"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    elements.append(meta_table)
    elements.append(Spacer(1, 16))

    # ==========================================
    # PERSONAL INFORMATION
    # ==========================================
    elements.append(Paragraph("PERSONAL INFORMATION", heading_style))
    elements.append(HRFlowable(width="100%", thickness=1, color=HexColor("#cccccc")))
    elements.append(Spacer(1, 6))

    personal = [
        ["Name:", "JOHNSON, MARCUS DWAYNE", "SSN:", "XXX-XX-4821"],
        ["Address:", "1247 Oak Valley Dr, Tampa, FL 33612", "DOB:", "03/15/1988"],
        ["Phone:", "(813) 555-0147", "Employer:", "Gulf Coast Construction LLC"],
    ]
    personal_table = Table(personal, colWidths=[1*inch, 2.7*inch, 0.8*inch, 2.5*inch])
    personal_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 0), (0, -1), HexColor("#666666")),
        ("TEXTCOLOR", (2, 0), (2, -1), HexColor("#666666")),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica-Bold"),
        ("FONTNAME", (3, 0), (3, -1), "Helvetica-Bold"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    elements.append(personal_table)
    elements.append(Spacer(1, 16))

    # ==========================================
    # CREDIT SCORES
    # ==========================================
    elements.append(Paragraph("CREDIT SCORE SUMMARY", heading_style))
    elements.append(HRFlowable(width="100%", thickness=1, color=HexColor("#cccccc")))
    elements.append(Spacer(1, 8))

    score_data = [
        ["Bureau", "Score", "Model", "Range", "Rating"],
        ["Equifax", "587", "FICO® Score 8", "300-850", "Fair"],
        ["Experian", "602", "FICO® Score 8", "300-850", "Fair"],
        ["TransUnion", "574", "VantageScore 3.0", "300-850", "Poor"],
    ]
    score_table = Table(score_data, colWidths=[1.4*inch, 0.8*inch, 1.6*inch, 1*inch, 1*inch])
    score_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BACKGROUND", (0, 0), (-1, 0), HexColor("#f0f0f5")),
        ("TEXTCOLOR", (1, 1), (1, -1), HexColor("#cc0000")),
        ("FONTNAME", (1, 1), (1, -1), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#dddddd")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("ALIGN", (1, 0), (1, -1), "CENTER"),
        ("ALIGN", (3, 0), (4, -1), "CENTER"),
    ]))
    elements.append(score_table)
    elements.append(Spacer(1, 6))
    elements.append(Paragraph(
        "Key Score Factors: High utilization on revolving accounts, "
        "presence of collection accounts, limited credit history length, "
        "recent late payments on installment accounts.",
        small_style
    ))
    elements.append(Spacer(1, 20))

    # ==========================================
    # NEGATIVE / DEROGATORY ACCOUNTS
    # ==========================================
    elements.append(Paragraph("NEGATIVE / DEROGATORY ACCOUNTS", heading_style))
    elements.append(HRFlowable(width="100%", thickness=1, color=HexColor("#cc0000")))
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(
        "The following accounts contain potentially inaccurate, unverifiable, or "
        "derogatory information that may be negatively impacting the consumer's credit scores.",
        negative_style
    ))
    elements.append(Spacer(1, 12))

    # --- Collection 1: Midland Credit ---
    elements.append(Paragraph("Midland Credit Management — Collection Account", subheading_style))
    coll1 = [
        ["Creditor:", "Midland Credit Management", "Bureau:", "Equifax"],
        ["Account #:", "MCM-8847291", "Status:", "Collection — Open"],
        ["Original Creditor:", "Capital One Bank NA", "Date Opened:", "06/2023"],
        ["Balance:", "$2,847.00", "Date Reported:", "03/2026"],
        ["Account Type:", "Collection", "Payment Status:", "Unpaid"],
    ]
    t1 = Table(coll1, colWidths=[1.3*inch, 2.2*inch, 1.2*inch, 2.3*inch])
    t1.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("TEXTCOLOR", (0, 0), (0, -1), HexColor("#888888")),
        ("TEXTCOLOR", (2, 0), (2, -1), HexColor("#888888")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("BOX", (0, 0), (-1, -1), 0.5, HexColor("#ffcccc")),
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#fff5f5")),
    ]))
    elements.append(t1)
    elements.append(Spacer(1, 12))

    # --- Collection 2: Portfolio Recovery ---
    elements.append(Paragraph("Portfolio Recovery Associates — Collection Account", subheading_style))
    coll2 = [
        ["Creditor:", "Portfolio Recovery Associates LLC", "Bureau:", "TransUnion"],
        ["Account #:", "PRA-5521038", "Status:", "Collection — Open"],
        ["Original Creditor:", "Synchrony Bank", "Date Opened:", "11/2022"],
        ["Balance:", "$1,392.00", "Date Reported:", "02/2026"],
        ["Account Type:", "Collection", "Payment Status:", "Unpaid"],
    ]
    t2 = Table(coll2, colWidths=[1.3*inch, 2.2*inch, 1.2*inch, 2.3*inch])
    t2.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("TEXTCOLOR", (0, 0), (0, -1), HexColor("#888888")),
        ("TEXTCOLOR", (2, 0), (2, -1), HexColor("#888888")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("BOX", (0, 0), (-1, -1), 0.5, HexColor("#ffcccc")),
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#fff5f5")),
    ]))
    elements.append(t2)
    elements.append(Spacer(1, 12))

    # --- Collection 3: LVNV Funding ---
    elements.append(Paragraph("LVNV Funding LLC — Collection Account", subheading_style))
    coll3 = [
        ["Creditor:", "LVNV Funding LLC", "Bureau:", "Experian"],
        ["Account #:", "LVNV-9934102", "Status:", "Collection — Open"],
        ["Original Creditor:", "Credit One Bank", "Date Opened:", "08/2023"],
        ["Balance:", "$978.00", "Date Reported:", "01/2026"],
        ["Account Type:", "Collection", "Payment Status:", "Unpaid"],
    ]
    t3 = Table(coll3, colWidths=[1.3*inch, 2.2*inch, 1.2*inch, 2.3*inch])
    t3.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("TEXTCOLOR", (0, 0), (0, -1), HexColor("#888888")),
        ("TEXTCOLOR", (2, 0), (2, -1), HexColor("#888888")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("BOX", (0, 0), (-1, -1), 0.5, HexColor("#ffcccc")),
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#fff5f5")),
    ]))
    elements.append(t3)
    elements.append(Spacer(1, 12))

    # --- Charge-Off 1 ---
    elements.append(Paragraph("Capital One — Charge-Off", subheading_style))
    co1 = [
        ["Creditor:", "Capital One Auto Finance", "Bureau:", "Equifax, Experian"],
        ["Account #:", "COAF-7713894", "Status:", "Charged Off"],
        ["Account Type:", "Auto Loan", "Date Opened:", "01/2021"],
        ["Balance:", "$4,221.00", "Date of Last Activity:", "09/2024"],
        ["Original Amount:", "$18,500.00", "Payment Status:", "Charged Off as Bad Debt"],
    ]
    t4 = Table(co1, colWidths=[1.3*inch, 2.2*inch, 1.5*inch, 2*inch])
    t4.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("TEXTCOLOR", (0, 0), (0, -1), HexColor("#888888")),
        ("TEXTCOLOR", (2, 0), (2, -1), HexColor("#888888")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("BOX", (0, 0), (-1, -1), 0.5, HexColor("#ffcccc")),
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#fff5f5")),
    ]))
    elements.append(t4)
    elements.append(Spacer(1, 12))

    # --- Late Payments ---
    elements.append(Paragraph("Synchrony Bank — 30 Days Late / 60 Days Late", subheading_style))
    lp1 = [
        ["Creditor:", "Synchrony Bank (Amazon Store Card)", "Bureau:", "TransUnion, Equifax"],
        ["Account #:", "SYN-4428810", "Status:", "Open — Delinquent"],
        ["Credit Limit:", "$3,500.00", "Current Balance:", "$3,189.00"],
        ["30 Days Late:", "3 occurrences (Aug, Oct, Dec 2025)", "", ""],
        ["60 Days Late:", "1 occurrence (Jan 2026)", "", ""],
    ]
    t5 = Table(lp1, colWidths=[1.3*inch, 2.7*inch, 1.2*inch, 1.8*inch])
    t5.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("TEXTCOLOR", (0, 0), (0, -1), HexColor("#888888")),
        ("TEXTCOLOR", (2, 0), (2, -1), HexColor("#888888")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("BOX", (0, 0), (-1, -1), 0.5, HexColor("#ffcccc")),
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#fff5f5")),
    ]))
    elements.append(t5)
    elements.append(Spacer(1, 12))

    # --- Collection 4: IC System ---
    elements.append(Paragraph("IC System — Collection (Medical Debt)", subheading_style))
    coll4 = [
        ["Creditor:", "IC System Inc.", "Bureau:", "Equifax, TransUnion"],
        ["Account #:", "ICS-0082947", "Status:", "Collection — Open"],
        ["Original Creditor:", "Tampa General Hospital", "Date Opened:", "04/2024"],
        ["Balance:", "$1,847.00", "Date Reported:", "03/2026"],
        ["Account Type:", "Medical Collection", "Payment Status:", "Unpaid"],
    ]
    t6 = Table(coll4, colWidths=[1.3*inch, 2.2*inch, 1.2*inch, 2.3*inch])
    t6.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("TEXTCOLOR", (0, 0), (0, -1), HexColor("#888888")),
        ("TEXTCOLOR", (2, 0), (2, -1), HexColor("#888888")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("BOX", (0, 0), (-1, -1), 0.5, HexColor("#ffcccc")),
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#fff5f5")),
    ]))
    elements.append(t6)
    elements.append(Spacer(1, 12))

    # --- Collection 5: Enhanced Recovery ---
    elements.append(Paragraph("Enhanced Recovery Company — Collection", subheading_style))
    coll5 = [
        ["Creditor:", "Enhanced Recovery Company LLC", "Bureau:", "Experian"],
        ["Account #:", "ERC-7729401", "Status:", "Collection — Open"],
        ["Original Creditor:", "AT&T Mobility", "Date Opened:", "02/2025"],
        ["Balance:", "$643.00", "Date Reported:", "04/2026"],
        ["Account Type:", "Telecom Collection", "Payment Status:", "Unpaid"],
    ]
    t7 = Table(coll5, colWidths=[1.3*inch, 2.2*inch, 1.2*inch, 2.3*inch])
    t7.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("TEXTCOLOR", (0, 0), (0, -1), HexColor("#888888")),
        ("TEXTCOLOR", (2, 0), (2, -1), HexColor("#888888")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("BOX", (0, 0), (-1, -1), 0.5, HexColor("#ffcccc")),
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#fff5f5")),
    ]))
    elements.append(t7)

    elements.append(PageBreak())

    # ==========================================
    # INQUIRIES
    # ==========================================
    elements.append(Paragraph("CREDIT INQUIRIES (Last 24 Months)", heading_style))
    elements.append(HRFlowable(width="100%", thickness=1, color=HexColor("#cccccc")))
    elements.append(Spacer(1, 8))

    inq_data = [
        ["Date", "Creditor", "Type", "Bureau"],
        ["03/15/2026", "Capital One", "Promotional", "TransUnion"],
        ["01/08/2026", "Comenity Bank", "Hard Inquiry", "Experian"],
        ["11/22/2025", "Synchrony Bank", "Hard Inquiry", "TransUnion"],
        ["09/10/2025", "Wells Fargo Auto", "Hard Inquiry", "Equifax"],
        ["07/03/2025", "Credit One Bank", "Hard Inquiry", "Experian"],
        ["04/18/2025", "Avant LLC", "Hard Inquiry", "TransUnion"],
    ]
    inq_table = Table(inq_data, colWidths=[1.2*inch, 2.5*inch, 1.5*inch, 1.5*inch])
    inq_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BACKGROUND", (0, 0), (-1, 0), HexColor("#f0f0f5")),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#dddddd")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
    ]))
    elements.append(inq_table)
    elements.append(Spacer(1, 20))

    # ==========================================
    # SUMMARY
    # ==========================================
    elements.append(Paragraph("AUDIT SUMMARY", heading_style))
    elements.append(HRFlowable(width="100%", thickness=1, color=HexColor("#cccccc")))
    elements.append(Spacer(1, 8))

    summary_data = [
        ["Category", "Count", "Total Balance"],
        ["Collection Accounts", "5", "$7,707.00"],
        ["Charge-Offs", "1", "$4,221.00"],
        ["Late Payments (30/60 day)", "4 occurrences", "$3,189.00"],
        ["Hard Inquiries", "5", "—"],
        ["", "", ""],
        ["TOTAL DEROGATORY ITEMS", "7 accounts", "$15,117.00"],
    ]
    sum_table = Table(summary_data, colWidths=[2.5*inch, 1.5*inch, 1.5*inch])
    sum_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("BACKGROUND", (0, 0), (-1, 0), HexColor("#f0f0f5")),
        ("BACKGROUND", (0, -1), (-1, -1), HexColor("#fff0f0")),
        ("TEXTCOLOR", (0, -1), (-1, -1), HexColor("#cc0000")),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#dddddd")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
    ]))
    elements.append(sum_table)
    elements.append(Spacer(1, 20))

    # Disclaimer
    elements.append(HRFlowable(width="100%", thickness=1, color=HexColor("#cccccc")))
    elements.append(Spacer(1, 8))
    elements.append(Paragraph(
        "DISCLAIMER: This report is generated for demonstration purposes. "
        "All consumer information, account numbers, and financial data are fictitious. "
        "Any resemblance to actual persons or accounts is purely coincidental. "
        "This report is prepared in compliance with FCRA Section 611 for credit repair analysis.",
        small_style
    ))
    elements.append(Spacer(1, 8))
    elements.append(Paragraph(
        "© 2026 Percision Credit Repair — Confidential",
        center_style
    ))

    doc.build(elements)
    print(f"[OK] Sample credit report generated: {OUTPUT_PATH}")
    return OUTPUT_PATH


if __name__ == "__main__":
    build_pdf()
