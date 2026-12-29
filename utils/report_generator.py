"""
Report Generator - PDF and Excel reports for Student Mental Health AI
"""
import os
import io
from datetime import datetime

# PDF
try:
    from reportlab.lib.pagesizes import A4, letter
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle,
                                     Paragraph, Spacer, HRFlowable)
    from reportlab.lib.units import inch
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

# Excel
try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False

RISK_COLORS = {
    'Low Risk': colors.HexColor('#28a745') if REPORTLAB_AVAILABLE else '#28a745',
    'Medium Risk': colors.HexColor('#ffc107') if REPORTLAB_AVAILABLE else '#ffc107',
    'High Risk': colors.HexColor('#dc3545') if REPORTLAB_AVAILABLE else '#dc3545',
}


def get_prediction_emotion(prediction):
    """Return the best available emotion from a prediction."""
    for field in (
        "final_emotion",
        "text_emotion",
        "speech_emotion",
        "behavior_emotion",
    ):
        value = getattr(prediction, field, None)
        if value is not None:
            value = str(value).strip()
            if value and value.lower() not in {"none", "null", "-"}:
                return value
    return "Unknown"


class ReportGenerator:

    def __init__(self, reports_dir):
        self.reports_dir = reports_dir
        os.makedirs(reports_dir, exist_ok=True)

    # ─── PDF ────────────────────────────────────────────────────────────────

    def generate_pdf_report(self, report_type: str, data: dict) -> str:
        if not REPORTLAB_AVAILABLE:
            raise RuntimeError("ReportLab not installed. Run: pip install reportlab")

        filename = f"{report_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = os.path.join(self.reports_dir, filename)

        doc = SimpleDocTemplate(filepath, pagesize=A4,
                                topMargin=0.5*inch, bottomMargin=0.5*inch)
        styles = getSampleStyleSheet()
        story = []

        # Title
        title_style = ParagraphStyle(
            'CustomTitle', parent=styles['Title'],
            textColor=colors.HexColor('#1a1a2e'),
            fontSize=20, spaceAfter=6
        )
        sub_style = ParagraphStyle(
            'Sub', parent=styles['Normal'],
            textColor=colors.grey, fontSize=10, spaceAfter=12
        )
        story.append(Paragraph("Student Mental Health AI", title_style))
        story.append(Paragraph(
            f"{report_type.replace('_', ' ').title()} Report — "
            f"Generated: {datetime.now().strftime('%d %B %Y, %H:%M')}",
            sub_style
        ))
        story.append(HRFlowable(width="100%", thickness=1,
                                color=colors.HexColor('#0066cc')))
        story.append(Spacer(1, 12))

        # Summary stats
        if 'stats' in data:
            story.append(Paragraph("Summary", styles['Heading2']))
            stats_data = [['Metric', 'Value']]
            for k, v in data['stats'].items():
                stats_data.append([str(k).replace('_', ' ').title(), str(v)])
            t = Table(stats_data, colWidths=[3*inch, 3*inch])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0066cc')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1),
                 [colors.whitesmoke, colors.white]),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('PADDING', (0, 0), (-1, -1), 6),
            ]))
            story.append(t)
            story.append(Spacer(1, 16))

        # Predictions table
        if 'predictions' in data and data['predictions']:
            story.append(Paragraph("Predictions Detail", styles['Heading2']))
            headers = ['Date', 'Type', 'Emotion', 'Confidence', 'Risk Level']
            rows = [headers]
            for p in data['predictions'][:50]:  # limit
                rows.append([
                    str(p.created_at)[:16] if p.created_at else '-',
                    str(p.prediction_type).title(),
                    get_prediction_emotion(p),
                    f"{p.confidence_score:.1f}%",
                    str(p.risk_level)
                ])
            col_w = [1.4*inch, 1*inch, 1.2*inch, 1.2*inch, 1.2*inch]
            t2 = Table(rows, colWidths=col_w)
            t2.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#343a40')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1),
                 [colors.whitesmoke, colors.white]),
                ('GRID', (0, 0), (-1, -1), 0.25, colors.lightgrey),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('PADDING', (0, 0), (-1, -1), 4),
            ]))
            story.append(t2)

        # Students table
        if 'students' in data and data['students']:
            story.append(Spacer(1, 12))
            story.append(Paragraph("Students", styles['Heading2']))
            headers = ['Name', 'Department', 'Attendance', 'CGPA', 'Stress']
            rows = [headers]
            for s in data['students'][:50]:
                rows.append([
                    getattr(s, 'full_name', '-'),
                    getattr(s, 'department', '-'),
                    f"{s.attendance:.0f}%",
                    f"{s.cgpa:.1f}",
                    str(s.stress_level)
                ])
            t3 = Table(rows, colWidths=[2*inch, 1.5*inch, 1*inch, 1*inch, 0.8*inch])
            t3.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6f42c1')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1),
                 [colors.whitesmoke, colors.white]),
                ('GRID', (0, 0), (-1, -1), 0.25, colors.lightgrey),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('PADDING', (0, 0), (-1, -1), 4),
            ]))
            story.append(t3)

        story.append(Spacer(1, 24))
        story.append(Paragraph(
            "Confidential — Student Mental Health AI System", sub_style
        ))

        doc.build(story)
        return filename

    # ─── EXCEL ──────────────────────────────────────────────────────────────

    def generate_excel_report(self, report_type: str, data: dict) -> str:
        if not OPENPYXL_AVAILABLE:
            raise RuntimeError("openpyxl not installed. Run: pip install openpyxl")

        filename = f"{report_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        filepath = os.path.join(self.reports_dir, filename)

        wb = openpyxl.Workbook()

        # ── Summary Sheet ──────────────────────────
        ws = wb.active
        ws.title = "Summary"
        self._write_header(ws, "Student Mental Health AI Report")
        ws.append([])
        ws.append(["Report Type", report_type.replace('_', ' ').title()])
        ws.append(["Generated", datetime.now().strftime('%d %B %Y %H:%M')])
        ws.append([])

        if 'stats' in data:
            ws.append(["Metric", "Value"])
            for k, v in data['stats'].items():
                ws.append([str(k).replace('_', ' ').title(), str(v)])

        self._auto_width(ws)

        # ── Predictions Sheet ──────────────────────
        if 'predictions' in data and data['predictions']:
            wp = wb.create_sheet("Predictions")
            self._write_header(wp, "Prediction Records")
            headers = ['ID', 'Student ID', 'Type', 'Text Emotion',
                       'Speech Emotion', 'Behaviour Emotion',
                       'Final Emotion', 'Confidence', 'Risk Level', 'Date']
            wp.append(headers)
            self._style_header_row(wp, 2)
            for p in data['predictions']:
                wp.append([
                    p.id, p.student_id, p.prediction_type,
                    p.text_emotion or '-',
                    p.speech_emotion or '-',
                    p.behavior_emotion or '-',
                    get_prediction_emotion(p),
                    f"{p.confidence_score:.1f}%",
                    p.risk_level,
                    str(p.created_at)[:16] if p.created_at else '-'
                ])
            self._auto_width(wp)

        # ── Students Sheet ─────────────────────────
        if 'students' in data and data['students']:
            ws2 = wb.create_sheet("Students")
            self._write_header(ws2, "Student Profiles")
            headers = ['ID', 'Name', 'Department', 'Age', 'Gender',
                       'Semester', 'Attendance', 'CGPA',
                       'Stress Level', 'Sleep Hours', 'Social Activity']
            ws2.append(headers)
            self._style_header_row(ws2, 2)
            for s in data['students']:
                ws2.append([
                    s.id,
                    getattr(s, 'full_name', '-'),
                    getattr(s, 'department', '-'),
                    s.age, s.gender, s.semester,
                    f"{s.attendance:.1f}%",
                    f"{s.cgpa:.2f}",
                    s.stress_level, s.sleep_hours, s.social_activity
                ])
            self._auto_width(ws2)

        wb.save(filepath)
        return filename

    # ─── HELPERS ────────────────────────────────────────────────────────────

    def _write_header(self, ws, title):
        ws.append([title])
        cell = ws.cell(1, 1)
        cell.font = Font(bold=True, size=14, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='0066CC')
        cell.alignment = Alignment(horizontal='center')

    def _style_header_row(self, ws, row_idx):
        for cell in ws[row_idx]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill('solid', fgColor='343A40')
            cell.alignment = Alignment(horizontal='center')

    def _auto_width(self, ws):
        for col in ws.columns:
            max_len = max((len(str(c.value)) for c in col if c.value), default=10)
            ws.column_dimensions[get_column_letter(col[0].column)].width = min(max_len + 4, 40)

def generate_student_report(user, sessions=None, behavior=None, predictions=None, stats=None):
    """
    Generate a professional Student Mental Health Report PDF.

    This report includes:
    - Student information
    - Overall risk summary
    - Wellness indicator
    - Dominant emotion
    - Latest prediction
    - Emotion distribution
    - Recent analysis history
    - AI-style explanation
    - Personalized recommendations
    - Disclaimer
    """

    if not REPORTLAB_AVAILABLE:
        raise RuntimeError(
            "ReportLab not installed. Run: pip install reportlab"
        )

    # ---------------------------------------------------------
    # IMPORTS USED ONLY BY THIS REPORT
    # ---------------------------------------------------------
    from reportlab.platypus import PageBreak

    # ---------------------------------------------------------
    # NORMALIZE DATA
    # ---------------------------------------------------------
    predictions = predictions or sessions or []
    stats = stats or {}

    # ---------------------------------------------------------
    # STUDENT NAME
    # ---------------------------------------------------------
    full_name = (
        getattr(user, "full_name", None)
        or getattr(user, "username", None)
        or "Student"
    )

    # ---------------------------------------------------------
    # BASIC STATISTICS
    # ---------------------------------------------------------
    total_sessions = len(predictions)

    low_risk = int(stats.get("low_risk", 0))
    medium_risk = int(stats.get("medium_risk", 0))
    high_risk = int(stats.get("high_risk", 0))

    # If statistics are missing, calculate them from predictions
    if total_sessions > 0 and (
        low_risk + medium_risk + high_risk == 0
    ):

        low_risk = 0
        medium_risk = 0
        high_risk = 0

        for prediction in predictions:

            risk = str(
                getattr(prediction, "risk_level", "")
            ).strip().lower()

            if risk == "low risk":
                low_risk += 1

            elif risk == "medium risk":
                medium_risk += 1

            elif risk == "high risk":
                high_risk += 1

    # ---------------------------------------------------------
    # EMOTION DISTRIBUTION
    # ---------------------------------------------------------
    emotion_counts = {}

    for prediction in predictions:

        emotion = get_prediction_emotion(prediction)

        if emotion and emotion != "Unknown":
            emotion = str(emotion).strip()

            if emotion:
                emotion_counts[emotion] = (
                    emotion_counts.get(emotion, 0) + 1
                )

    if emotion_counts:

        dominant_emotion = max(
            emotion_counts,
            key=emotion_counts.get
        )

    else:

        dominant_emotion = stats.get(
            "dominant_emotion",
            "No Data"
        )

        # Handle the older dictionary format safely
        if isinstance(dominant_emotion, dict):
            dominant_emotion = dominant_emotion.get(
                "emotion",
                "No Data"
            )

    # ---------------------------------------------------------
    # LATEST PREDICTION
    # ---------------------------------------------------------
    latest_prediction = (
        predictions[0]
        if predictions
        else None
    )

    latest_emotion = (
        get_prediction_emotion(latest_prediction)
        if latest_prediction
        else "No Data"
    )

    latest_risk = (
        getattr(
            latest_prediction,
            "risk_level",
            "No Data"
        )
        if latest_prediction
        else "No Data"
    )

    latest_confidence = (
        getattr(
            latest_prediction,
            "confidence_score",
            0
        )
        if latest_prediction
        else 0
    )

    # ---------------------------------------------------------
    # WELLNESS INDICATOR
    #
    # This is a project-generated indicator based on the
    # distribution of recorded risk levels.
    # It is NOT a clinical diagnosis.
    # ---------------------------------------------------------
    if total_sessions > 0:

        weighted_risk = (
            (low_risk * 0)
            + (medium_risk * 50)
            + (high_risk * 100)
        )

        wellness_score = round(
            100 - (weighted_risk / total_sessions)
        )

        wellness_score = max(
            0,
            min(100, wellness_score)
        )

    else:

        wellness_score = 0

    # ---------------------------------------------------------
    # WELLNESS LABEL
    # ---------------------------------------------------------
    if wellness_score >= 70:

        wellness_label = "Good"

    elif wellness_score >= 40:

        wellness_label = "Needs Attention"

    else:

        wellness_label = "High Concern"

    # ---------------------------------------------------------
    # RECOMMENDATIONS
    # ---------------------------------------------------------
    recommendations = []

    latest_risk_lower = str(
        latest_risk
    ).lower()

    dominant_lower = str(
        dominant_emotion
    ).lower()

    if "high" in latest_risk_lower:

        recommendations.append(
            "Consider speaking with a trusted person, "
            "faculty mentor, counselor, or qualified "
            "mental-health professional if difficulties persist."
        )

    elif "medium" in latest_risk_lower:

        recommendations.append(
            "Maintain a regular study and rest routine "
            "and monitor changes in your emotional wellbeing."
        )

    else:

        recommendations.append(
            "Continue maintaining healthy study, sleep, "
            "social, and self-care habits."
        )

    if (
        "stress" in dominant_lower
        or "anxiety" in dominant_lower
    ):

        recommendations.append(
            "Use short relaxation or breathing breaks "
            "during study sessions."
        )

    if "sad" in dominant_lower:

        recommendations.append(
            "Stay connected with supportive friends, "
            "family members, or mentors."
        )

    recommendations.append(
        "Take regular breaks during long study sessions."
    )

    recommendations.append(
        "Maintain a consistent sleep schedule."
    )

    recommendations.append(
        "If emotional difficulties continue or become "
        "severe, seek support from a qualified professional."
    )

    # Remove duplicate recommendations
    recommendations = list(
        dict.fromkeys(recommendations)
    )

    # ---------------------------------------------------------
    # PDF SETUP
    # ---------------------------------------------------------
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.55 * inch,
        leftMargin=0.55 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch
    )

    styles = getSampleStyleSheet()

    # ---------------------------------------------------------
    # CUSTOM STYLES
    # ---------------------------------------------------------
    title_style = ParagraphStyle(
        "MindGuardTitle",
        parent=styles["Title"],
        fontSize=22,
        leading=26,
        alignment=1,
        textColor=colors.HexColor("#1a1a2e"),
        spaceAfter=8
    )

    subtitle_style = ParagraphStyle(
        "MindGuardSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        alignment=1,
        textColor=colors.HexColor("#666666"),
        spaceAfter=12
    )

    heading_style = ParagraphStyle(
        "MindGuardHeading",
        parent=styles["Heading2"],
        fontSize=15,
        leading=19,
        textColor=colors.HexColor("#1a1a2e"),
        spaceBefore=10,
        spaceAfter=8
    )

    normal_style = ParagraphStyle(
        "MindGuardNormal",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor("#333333")
    )

    small_style = ParagraphStyle(
        "MindGuardSmall",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#555555")
    )

    center_style = ParagraphStyle(
        "MindGuardCenter",
        parent=normal_style,
        alignment=1
    )

    score_style = ParagraphStyle(
        "MindGuardScore",
        parent=styles["Heading1"],
        fontSize=30,
        leading=34,
        alignment=1,
        textColor=colors.HexColor("#0066cc"),
        spaceAfter=3
    )

    def badge(text, background, text_color=colors.white):
        style = ParagraphStyle(
            "Badge",
            parent=small_style,
            fontSize=7.5,
            leading=9,
            alignment=1,
            textColor=text_color,
            backColor=background,
            borderColor=background,
            borderWidth=0.5,
            borderPadding=3,
            borderRadius=4,
        )
        return Paragraph(f"<b>{text}</b>", style)

    def risk_badge(risk):
        risk_text = str(risk)
        if risk_text == "Low Risk":
            return badge(risk_text, colors.HexColor("#198754"))
        if risk_text == "Medium Risk":
            return badge(risk_text, colors.HexColor("#f0ad00"), colors.white)
        if risk_text == "High Risk":
            return badge(risk_text, colors.HexColor("#dc3545"))
        return badge(risk_text, colors.HexColor("#6c757d"))

    def emotion_badge(emotion):
        emotion_text = str(emotion)
        palette = {
            "Anxiety": "#7c3aed",
            "Stress": "#dc3545",
            "Sad": "#3b82f6",
            "Happy": "#16a34a",
            "Neutral": "#64748b",
            "Angry": "#b91c1c",
        }
        return badge(
            emotion_text,
            colors.HexColor(palette.get(emotion_text, "#475569"))
        )

    # ---------------------------------------------------------
    # STORY
    # ---------------------------------------------------------
    story = []

    # =========================================================
    # PAGE 1 — OVERVIEW
    # =========================================================

    story.append(
        Paragraph(
            "MindGuard",
            title_style
        )
    )

    story.append(
        Paragraph(
            "AI-Powered Student Mental Health Monitoring System",
            subtitle_style
        )
    )

    story.append(
        HRFlowable(
            width="100%",
            thickness=2,
            color=colors.HexColor("#0066cc")
        )
    )

    story.append(Spacer(1, 12))

    story.append(
        Paragraph(
            "Student Mental Health Report",
            heading_style
        )
    )

    # ---------------------------------------------------------
    # STUDENT INFORMATION
    # ---------------------------------------------------------
    student_info = [
        ["Student Name", str(full_name)],
        [
            "Generated",
            datetime.now().strftime(
                "%d %B %Y, %I:%M %p"
            )
        ],
        [
            "Report Type",
            "Personal Mental Health Analysis"
        ]
    ]

    student_table = Table(
        student_info,
        colWidths=[2.1 * inch, 4.0 * inch]
    )

    student_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (0, -1),
                colors.HexColor("#eef5ff")
            ),
            (
                "FONTNAME",
                (0, 0),
                (0, -1),
                "Helvetica-Bold"
            ),
            (
                "FONTSIZE",
                (0, 0),
                (-1, -1),
                9
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#dddddd")
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),
            (
                "PADDING",
                (0, 0),
                (-1, -1),
                7
            )
        ])
    )

    story.append(student_table)
    story.append(Spacer(1, 15))

    # ---------------------------------------------------------
    # WELLNESS SCORE CARD
    # ---------------------------------------------------------
    story.append(
        Paragraph(
            "Overall Wellness Indicator",
            heading_style
        )
    )

    score_data = [
        [
            Paragraph(
                f"<b>{wellness_score}</b> / 100",
                score_style
            ),
            Paragraph(
                f"<b>{wellness_label}</b><br/>"
                f"Based on recorded risk-level distribution",
                center_style
            )
        ]
    ]

    score_table = Table(
        score_data,
        colWidths=[3.0 * inch, 3.0 * inch]
    )

    score_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, -1),
                colors.HexColor("#f4f9ff")
            ),
            (
                "BOX",
                (0, 0),
                (-1, -1),
                1,
                colors.HexColor("#c9def7")
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),
            (
                "ALIGN",
                (0, 0),
                (-1, -1),
                "CENTER"
            ),
            (
                "PADDING",
                (0, 0),
                (-1, -1),
                14
            )
        ])
    )

    story.append(score_table)
    story.append(Spacer(1, 15))

    # ---------------------------------------------------------
    # RISK SUMMARY
    # ---------------------------------------------------------
    story.append(
        Paragraph(
            "Risk Summary",
            heading_style
        )
    )

    risk_data = [
        [
            "Low Risk",
            "Medium Risk",
            "High Risk",
            "Total Sessions"
        ],
        [
            str(low_risk),
            str(medium_risk),
            str(high_risk),
            str(total_sessions)
        ]
    ]

    risk_table = Table(
        risk_data,
        colWidths=[
            1.5 * inch,
            1.5 * inch,
            1.5 * inch,
            1.5 * inch
        ]
    )

    risk_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#343a40")
            ),
            (
                "TEXTCOLOR",
                (0, 0),
                (-1, 0),
                colors.white
            ),
            ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#198754")),
            ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#f0ad00")),
            ("BACKGROUND", (2, 0), (2, 0), colors.HexColor("#dc3545")),
            ("BACKGROUND", (3, 0), (3, 0), colors.HexColor("#343a40")),
            (
                "FONTNAME",
                (0, 0),
                (-1, 0),
                "Helvetica-Bold"
            ),
            (
                "ALIGN",
                (0, 0),
                (-1, -1),
                "CENTER"
            ),
            (
                "FONTSIZE",
                (0, 0),
                (-1, -1),
                9
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#dddddd")
            ),
            (
                "PADDING",
                (0, 0),
                (-1, -1),
                8
            ),
            (
                "BACKGROUND",
                (0, 1),
                (-1, 1),
                colors.whitesmoke
            )
        ])
    )

    story.append(risk_table)
    story.append(Spacer(1, 15))

    # ---------------------------------------------------------
    # CURRENT RESULT
    # ---------------------------------------------------------
    story.append(
        Paragraph(
            "Current Analysis",
            heading_style
        )
    )

    current_data = [
        ["Dominant Emotion", str(dominant_emotion)],
        ["Latest Emotion", emotion_badge(latest_emotion)],
        ["Latest Risk", risk_badge(latest_risk)],
        [
            "Latest Confidence",
            f"{float(latest_confidence):.1f}%"
        ]
    ]

    current_table = Table(
        current_data,
        colWidths=[2.2 * inch, 3.8 * inch]
    )

    current_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (0, -1),
                colors.HexColor("#eef5ff")
            ),
            (
                "FONTNAME",
                (0, 0),
                (0, -1),
                "Helvetica-Bold"
            ),
            (
                "FONTSIZE",
                (0, 0),
                (-1, -1),
                9
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#dddddd")
            ),
            (
                "PADDING",
                (0, 0),
                (-1, -1),
                7
            )
        ])
    )

    story.append(current_table)

    # =========================================================
    # PAGE 2 — EMOTION ANALYSIS
    # =========================================================

    story.append(PageBreak())

    story.append(
        Paragraph(
            "Emotion Analysis",
            title_style
        )
    )

    story.append(
        Paragraph(
            "Distribution of recorded AI predictions",
            subtitle_style
        )
    )

    # ---------------------------------------------------------
    # EMOTION TABLE
    # ---------------------------------------------------------
    if emotion_counts:

        emotion_rows = [
            ["Emotion", "Occurrences", "Percentage"]
        ]

        for emotion, count in sorted(
            emotion_counts.items(),
            key=lambda item: item[1],
            reverse=True
        ):

            percentage = (
                count / total_sessions * 100
                if total_sessions
                else 0
            )

            emotion_rows.append([
                str(emotion),
                str(count),
                f"{percentage:.1f}%"
            ])

        emotion_table = Table(
            emotion_rows,
            colWidths=[
                2.5 * inch,
                1.5 * inch,
                2.0 * inch
            ],
            repeatRows=1
        )

        emotion_table.setStyle(
            TableStyle([
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#0066cc")
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.white
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold"
                ),
                (
                    "ALIGN",
                    (1, 0),
                    (-1, -1),
                    "CENTER"
                ),
                (
                    "FONTSIZE",
                    (0, 0),
                    (-1, -1),
                    9
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.HexColor("#dddddd")
                ),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [
                        colors.whitesmoke,
                        colors.white
                    ]
                ),
                (
                    "PADDING",
                    (0, 0),
                    (-1, -1),
                    7
                )
            ])
        )

        story.append(emotion_table)

    else:

        story.append(
            Paragraph(
                "No emotion analysis data is available.",
                normal_style
            )
        )

    story.append(Spacer(1, 20))

    # ---------------------------------------------------------
    # AI OBSERVATION
    # ---------------------------------------------------------
    story.append(
        Paragraph(
            "AI Observation",
            heading_style
        )
    )

    if total_sessions:

        observation = (
            f"The system recorded <b>{total_sessions}</b> "
            f"analysis sessions. The most frequently detected "
            f"emotion was <b>{dominant_emotion}</b>. "
            f"The latest recorded result was "
            f"<b>{latest_emotion}</b> with a "
            f"<b>{latest_risk}</b> risk classification."
        )

    else:

        observation = (
            "There are not enough recorded analysis sessions "
            "to generate an observation."
        )

    observation_box = Table(
        [[Paragraph(
            observation,
            normal_style
        )]],
        colWidths=[6.0 * inch]
    )

    observation_box.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, -1),
                colors.HexColor("#e8f7fa")
            ),
            (
                "BOX",
                (0, 0),
                (-1, -1),
                0.8,
                colors.HexColor("#8fd3dc")
            ),
            (
                "PADDING",
                (0, 0),
                (-1, -1),
                12
            )
        ])
    )

    story.append(observation_box)
    story.append(Spacer(1, 20))

    # ---------------------------------------------------------
    # EXPLANATION
    # ---------------------------------------------------------
    story.append(
        Paragraph(
            "How the Result Was Determined",
            heading_style
        )
    )

    explanation = (
        "MindGuard combines recorded analysis results from the "
        "available student analysis modules. Depending on the "
        "session, these may include text emotion, speech emotion, "
        "behavior analysis, and multi-modal prediction. "
        "The report summarizes the predictions stored in the "
        "system database."
    )

    story.append(
        Paragraph(
            explanation,
            normal_style
        )
    )

    # =========================================================
    # PAGE 3 — HISTORY & RECOMMENDATIONS
    # =========================================================

    story.append(PageBreak())

    story.append(
        Paragraph(
            "Analysis History",
            title_style
        )
    )

    story.append(
        Paragraph(
            "Recent recorded predictions",
            subtitle_style
        )
    )

    # ---------------------------------------------------------
    # HISTORY TABLE
    # ---------------------------------------------------------
    if predictions:

        history_data = [
            [
                "Date",
                "Type",
                "Emotion",
                "Confidence",
                "Risk"
            ]
        ]

        for prediction in predictions[:30]:

            created_at = getattr(
                prediction,
                "created_at",
                None
            )

            prediction_type = getattr(
                prediction,
                "prediction_type",
                "-"
            )

            emotion = get_prediction_emotion(prediction)

            confidence = getattr(
                prediction,
                "confidence_score",
                0
            )

            risk = getattr(
                prediction,
                "risk_level",
                "-"
            )

            history_data.append([
                str(created_at)[:16]
                if created_at
                else "-",

                str(prediction_type).title(),

                emotion_badge(emotion),

                f"{float(confidence):.1f}%",

                risk_badge(risk)
            ])

        history_table = Table(
            history_data,
            colWidths=[
                1.45 * inch,
                1.05 * inch,
                1.25 * inch,
                1.05 * inch,
                1.2 * inch
            ],
            repeatRows=1
        )

        history_table.setStyle(
            TableStyle([
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#028090")
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.white
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold"
                ),
                (
                    "FONTSIZE",
                    (0, 0),
                    (-1, -1),
                    7.5
                ),
                (
                    "ALIGN",
                    (2, 1),
                    (4, -1),
                    "CENTER"
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.4,
                    colors.HexColor("#dddddd")
                ),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [
                        colors.white,
                        colors.HexColor("#f6f6f6")
                    ]
                ),
                (
                    "PADDING",
                    (0, 0),
                    (-1, -1),
                    5
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "MIDDLE"
                )
            ])
        )

        story.append(history_table)

    else:

        story.append(
            Paragraph(
                "No analysis sessions recorded yet.",
                normal_style
            )
        )

    story.append(Spacer(1, 20))

    # ---------------------------------------------------------
    # RECOMMENDATIONS
    # ---------------------------------------------------------
    story.append(
        Paragraph(
            "Personalized Recommendations",
            heading_style
        )
    )

    recommendation_rows = []

    for index, recommendation in enumerate(
        recommendations,
        start=1
    ):

        recommendation_rows.append([
            f"{index}.",
            Paragraph(
                recommendation,
                normal_style
            )
        ])

    recommendation_table = Table(
        recommendation_rows,
        colWidths=[
            0.45 * inch,
            5.55 * inch
        ]
    )

    recommendation_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (0, -1),
                colors.HexColor("#e8f5e9")
            ),
            (
                "FONTNAME",
                (0, 0),
                (0, -1),
                "Helvetica-Bold"
            ),
            (
                "TEXTCOLOR",
                (0, 0),
                (0, -1),
                colors.HexColor("#198754")
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.4,
                colors.HexColor("#dddddd")
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "TOP"
            ),
            (
                "PADDING",
                (0, 0),
                (-1, -1),
                7
            )
        ])
    )

    story.append(recommendation_table)
    story.append(Spacer(1, 20))

    # ---------------------------------------------------------
    # IMPORTANT DISCLAIMER
    # ---------------------------------------------------------
    story.append(
        Paragraph(
            "Important Disclaimer",
            heading_style
        )
    )

    disclaimer = (
        "MindGuard is an educational and monitoring system "
        "developed as a student project. The AI predictions, "
        "risk classifications, wellness indicator, and "
        "recommendations are intended for informational purposes "
        "only. They are not a medical diagnosis and should not "
        "replace assessment or treatment from a qualified "
        "mental-health professional. If a student is experiencing "
        "serious or persistent emotional difficulties, appropriate "
        "professional support should be considered."
    )

    disclaimer_box = Table(
        [[Paragraph(
            disclaimer,
            small_style
        )]],
        colWidths=[6.0 * inch]
    )

    disclaimer_box.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, -1),
                colors.HexColor("#fff8e1")
            ),
            (
                "BOX",
                (0, 0),
                (-1, -1),
                0.8,
                colors.HexColor("#e0c36e")
            ),
            (
                "PADDING",
                (0, 0),
                (-1, -1),
                10
            )
        ])
    )

    story.append(disclaimer_box)
    story.append(Spacer(1, 15))

    # ---------------------------------------------------------
    # FOOTER
    # ---------------------------------------------------------
    story.append(
        Paragraph(
            "Confidential — MindGuard AI Student Mental Health System",
            subtitle_style
        )
    )

    # ---------------------------------------------------------
    # BUILD PDF WITH PROFESSIONAL FOOTER
    # ---------------------------------------------------------
    def draw_footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#d9e2f2"))
        canvas.setLineWidth(0.6)
        canvas.line(0.55 * inch, 0.38 * inch, A4[0] - 0.55 * inch, 0.38 * inch)
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor("#6c757d"))
        canvas.drawString(0.55 * inch, 0.22 * inch, "MindGuard • Confidential Student Report")
        canvas.drawRightString(A4[0] - 0.55 * inch, 0.22 * inch, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=draw_footer, onLaterPages=draw_footer)

    pdf_bytes = buffer.getvalue()

    buffer.close()

    return pdf_bytes