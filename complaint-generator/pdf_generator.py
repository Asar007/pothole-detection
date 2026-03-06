"""
PDF Complaint Generator using ReportLab.
Generates bilingual (English/Hindi) complaint forms for Indian authorities.
"""

import io
import base64
from datetime import datetime
from typing import Dict, Any, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image
import qrcode


class ComplaintPDFGenerator:
    """Generate PDF complaint documents for pothole reports."""

    MAX_IMAGES = 3
    MAX_IMAGE_WIDTH = 180
    MAX_IMAGE_HEIGHT = 135

    def __init__(self):
        """Initialize PDF generator."""
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

    def _setup_custom_styles(self):
        """Set up custom paragraph styles."""
        self.styles.add(ParagraphStyle(
            name='Title_Custom',
            parent=self.styles['Heading1'],
            fontSize=18,
            spaceAfter=20,
            alignment=1,  # Center
            textColor=colors.HexColor('#1a365d')
        ))
        self.styles.add(ParagraphStyle(
            name='Subtitle',
            parent=self.styles['Normal'],
            fontSize=12,
            spaceAfter=10,
            alignment=1,
            textColor=colors.HexColor('#4a5568')
        ))
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading2'],
            fontSize=12,
            spaceBefore=15,
            spaceAfter=8,
            textColor=colors.HexColor('#2c5282'),
            borderPadding=5
        ))
        self.styles.add(ParagraphStyle(
            name='FieldLabel',
            parent=self.styles['Normal'],
            fontSize=9,
            textColor=colors.HexColor('#718096')
        ))
        self.styles.add(ParagraphStyle(
            name='FieldValue',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#1a202c')
        ))
        self.styles.add(ParagraphStyle(
            name='SeverityHigh',
            parent=self.styles['Normal'],
            fontSize=11,
            textColor=colors.HexColor('#c53030'),
            fontName='Helvetica-Bold'
        ))
        self.styles.add(ParagraphStyle(
            name='SeverityMedium',
            parent=self.styles['Normal'],
            fontSize=11,
            textColor=colors.HexColor('#d69e2e'),
            fontName='Helvetica-Bold'
        ))
        self.styles.add(ParagraphStyle(
            name='SeverityLow',
            parent=self.styles['Normal'],
            fontSize=11,
            textColor=colors.HexColor('#38a169'),
            fontName='Helvetica-Bold'
        ))

    def generate(
        self,
        complaint_data: Dict[str, Any],
        evidence_images: List[bytes],
        output_path: Optional[str] = None
    ) -> bytes:
        """Generate complaint PDF."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=1.5*cm,
            leftMargin=1.5*cm,
            topMargin=1.5*cm,
            bottomMargin=1.5*cm
        )

        story = []

        # Header
        story.append(Paragraph("POTHOLE COMPLAINT REPORT", self.styles['Title_Custom']))
        story.append(Paragraph("Automated Pothole Detection & Complaint System", self.styles['Subtitle']))
        story.append(Spacer(1, 10))

        # Reference Number Box
        ref_data = [[
            Paragraph(f"<b>Reference Number:</b> {complaint_data['reference_number']}", self.styles['FieldValue']),
            Paragraph(f"<b>Date:</b> {datetime.now().strftime('%d/%m/%Y %H:%M')}", self.styles['FieldValue'])
        ]]
        ref_table = Table(ref_data, colWidths=[280, 200])
        ref_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#ebf8ff')),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#3182ce')),
            ('PADDING', (0, 0), (-1, -1), 10),
        ]))
        story.append(ref_table)
        story.append(Spacer(1, 15))

        # Authority Section
        story.append(Paragraph("TO: CONCERNED AUTHORITY", self.styles['SectionHeader']))
        authority = complaint_data.get('authority', {})
        auth_data = [
            ['Authority Type:', authority.get('type', 'PWD')],
            ['Department:', authority.get('name', 'Public Works Department')],
            ['Email:', authority.get('email', 'N/A')],
        ]
        auth_table = Table(auth_data, colWidths=[120, 360])
        auth_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#4a5568')),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(auth_table)
        story.append(Spacer(1, 10))

        # Location Section
        story.append(Paragraph("POTHOLE LOCATION DETAILS", self.styles['SectionHeader']))
        location = complaint_data.get('location', {})
        loc_data = [
            ['Address:', location.get('full_address', 'N/A')],
            ['Road:', location.get('road_name', 'N/A')],
            ['Area:', location.get('area', 'N/A')],
            ['City/District:', f"{location.get('city', 'N/A')}, {location.get('district', 'N/A')}"],
            ['State:', location.get('state', 'N/A')],
            ['GPS Coordinates:', location.get('coordinates', 'N/A')],
        ]
        if location.get('google_maps_link'):
            loc_data.append(['Google Maps:', location.get('google_maps_link', '')])

        loc_table = Table(loc_data, colWidths=[120, 360])
        loc_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#4a5568')),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        story.append(loc_table)
        story.append(Spacer(1, 10))

        # Pothole Details Section
        story.append(Paragraph("POTHOLE SEVERITY ASSESSMENT", self.styles['SectionHeader']))
        pothole = complaint_data.get('pothole', {})

        severity_level = pothole.get('severity_level', 'stage_2_moderate')
        if 'severe' in severity_level:
            severity_style = self.styles['SeverityHigh']
            severity_bg = colors.HexColor('#fed7d7')
        elif 'moderate' in severity_level:
            severity_style = self.styles['SeverityMedium']
            severity_bg = colors.HexColor('#fefcbf')
        else:
            severity_style = self.styles['SeverityLow']
            severity_bg = colors.HexColor('#c6f6d5')

        severity_text = pothole.get('severity_title_en', 'Moderate Pothole')
        priority_text = pothole.get('priority', 'Medium')

        sev_data = [[
            Paragraph(f"<b>Severity:</b> {severity_text}", severity_style),
            Paragraph(f"<b>Priority:</b> {priority_text}", self.styles['FieldValue'])
        ]]
        sev_table = Table(sev_data, colWidths=[280, 200])
        sev_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), severity_bg),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
            ('PADDING', (0, 0), (-1, -1), 10),
        ]))
        story.append(sev_table)
        story.append(Spacer(1, 8))

        # Detection stats
        det_data = [
            ['Potholes Detected:', str(pothole.get('detection_count', 1))],
            ['Detection Confidence:', f"{pothole.get('avg_confidence', 0.8)*100:.1f}%"],
            ['Description (EN):', pothole.get('description_en', 'Pothole detected requiring attention.')],
        ]
        det_table = Table(det_data, colWidths=[120, 360])
        det_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#4a5568')),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        story.append(det_table)
        story.append(Spacer(1, 10))

        # Evidence Images Section
        if evidence_images:
            story.append(Paragraph("PHOTOGRAPHIC EVIDENCE", self.styles['SectionHeader']))
            processed_images = self._process_images(evidence_images)

            if processed_images:
                # Create image table (up to 3 images in a row)
                img_row = []
                for img_buffer in processed_images[:3]:
                    img = RLImage(img_buffer, width=self.MAX_IMAGE_WIDTH, height=self.MAX_IMAGE_HEIGHT)
                    img_row.append(img)

                # Pad with empty cells if needed
                while len(img_row) < 3:
                    img_row.append('')

                img_table = Table([img_row], colWidths=[185, 185, 185])
                img_table.setStyle(TableStyle([
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('PADDING', (0, 0), (-1, -1), 5),
                ]))
                story.append(img_table)
                story.append(Paragraph(
                    f"<i>Evidence images captured from dashcam video ({len(processed_images)} frames)</i>",
                    self.styles['FieldLabel']
                ))
            story.append(Spacer(1, 10))

        # QR Code and Declaration
        story.append(Paragraph("DECLARATION & TRACKING", self.styles['SectionHeader']))

        qr_buffer = self._generate_qr_code(complaint_data['reference_number'])
        qr_img = RLImage(qr_buffer, width=80, height=80)

        declaration_text = """This complaint has been automatically generated by the PotholeAI Detection System
        based on dashcam video analysis. The location coordinates and severity assessment are computer-generated.
        The concerned authority is requested to verify and take necessary action."""

        decl_data = [[
            qr_img,
            Paragraph(declaration_text, self.styles['FieldValue'])
        ]]
        decl_table = Table(decl_data, colWidths=[100, 380])
        decl_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('PADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(decl_table)
        story.append(Spacer(1, 15))

        # Footer
        footer_text = f"""
        <b>Generated by:</b> PotholeAI - Automated Pothole Detection & Complaint System<br/>
        <b>Timestamp:</b> {datetime.now().strftime('%d/%m/%Y %H:%M:%S IST')}<br/>
        <b>Reference:</b> {complaint_data['reference_number']}
        """
        story.append(Paragraph(footer_text, self.styles['FieldLabel']))

        # Build PDF
        doc.build(story)
        pdf_bytes = buffer.getvalue()
        buffer.close()

        if output_path:
            with open(output_path, 'wb') as f:
                f.write(pdf_bytes)

        return pdf_bytes

    def _process_images(self, images: List[bytes]) -> List[io.BytesIO]:
        """Process images for PDF inclusion."""
        processed = []

        for img_bytes in images[:self.MAX_IMAGES]:
            try:
                img = Image.open(io.BytesIO(img_bytes))
                if img.mode in ('RGBA', 'P'):
                    img = img.convert('RGB')

                img.thumbnail(
                    (self.MAX_IMAGE_WIDTH * 2, self.MAX_IMAGE_HEIGHT * 2),
                    Image.Resampling.LANCZOS
                )

                buffer = io.BytesIO()
                img.save(buffer, format='JPEG', quality=85)
                buffer.seek(0)
                processed.append(buffer)

            except Exception as e:
                print(f"Error processing image: {e}")
                continue

        return processed

    def _generate_qr_code(self, reference_number: str) -> io.BytesIO:
        """Generate QR code for complaint tracking."""
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=4,
            border=2,
        )
        qr.add_data(f"POTHOLE-COMPLAINT:{reference_number}")
        qr.make(fit=True)

        img = qr.make_image(fill_color="black", back_color="white")
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)

        return buffer


def create_complaint_data(
    reference_number: str,
    complainant: Dict[str, str],
    location: Dict[str, str],
    severity_info: Dict[str, Any],
    authority_info: Dict[str, str],
    detection_stats: Dict[str, Any]
) -> Dict[str, Any]:
    """Helper to create properly formatted complaint data."""
    return {
        'reference_number': reference_number,
        'complainant': complainant,
        'location': location,
        'pothole': {
            'severity_level': severity_info.get('severity_level', 'stage_2_moderate'),
            'severity_title_en': severity_info.get('title_en', 'Pothole'),
            'severity_title_hi': severity_info.get('title_hi', 'गड्ढा'),
            'description_en': severity_info.get('description_en', 'Pothole detected on road.'),
            'description_hi': severity_info.get('description_hi', 'सड़क पर गड्ढा पाया गया।'),
            'priority': severity_info.get('priority', 'Medium'),
            'priority_hi': severity_info.get('priority_hi', 'मध्यम'),
            'detection_count': detection_stats.get('count', 1),
            'avg_confidence': detection_stats.get('avg_confidence', 0.8)
        },
        'authority': authority_info,
        'generated_at': datetime.utcnow().isoformat()
    }
