"""
Email submission for pothole complaints.
Sends complaints to government authorities via SMTP.
"""

import os
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from typing import Optional, Tuple
from dataclasses import dataclass


@dataclass
class EmailConfig:
    """SMTP configuration."""
    host: str
    port: int
    username: str
    password: str
    from_email: str
    from_name: str = "Pothole Detection System"
    use_tls: bool = True


@dataclass
class EmailResult:
    """Email sending result."""
    success: bool
    message_id: Optional[str] = None
    error: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            'success': self.success,
            'message_id': self.message_id,
            'error': self.error
        }


class EmailSubmitter:
    """
    Submit complaints via email to government authorities.
    """

    def __init__(self, config: Optional[EmailConfig] = None):
        """
        Initialize email submitter.

        Args:
            config: Email configuration. If None, loads from environment.
        """
        if config:
            self.config = config
        else:
            self.config = EmailConfig(
                host=os.environ.get('SMTP_HOST', 'smtp.gmail.com'),
                port=int(os.environ.get('SMTP_PORT', '587')),
                username=os.environ.get('SMTP_USER', ''),
                password=os.environ.get('SMTP_PASSWORD', ''),
                from_email=os.environ.get('SMTP_FROM_EMAIL', os.environ.get('SMTP_USER', '')),
                from_name=os.environ.get('SMTP_FROM_NAME', 'Pothole Detection System')
            )

    def send_complaint(
        self,
        to_email: str,
        reference_number: str,
        pdf_attachment: bytes,
        location_summary: str,
        severity: str,
        cc_email: Optional[str] = None
    ) -> EmailResult:
        """
        Send complaint email with PDF attachment.

        Args:
            to_email: Recipient email (authority)
            reference_number: Complaint reference number
            pdf_attachment: PDF file bytes
            location_summary: Brief location description
            severity: Severity level
            cc_email: Optional CC email

        Returns:
            EmailResult with success status
        """
        # Build email
        msg = MIMEMultipart()
        msg['From'] = f"{self.config.from_name} <{self.config.from_email}>"
        msg['To'] = to_email
        msg['Subject'] = self._build_subject(reference_number, severity)

        if cc_email:
            msg['Cc'] = cc_email

        # Email body
        body = self._build_body(reference_number, location_summary, severity)
        msg.attach(MIMEText(body, 'html'))

        # Attach PDF
        pdf_part = MIMEBase('application', 'pdf')
        pdf_part.set_payload(pdf_attachment)
        encoders.encode_base64(pdf_part)
        pdf_part.add_header(
            'Content-Disposition',
            f'attachment; filename="Pothole_Complaint_{reference_number}.pdf"'
        )
        msg.attach(pdf_part)

        # Send email
        try:
            if self.config.use_tls:
                context = ssl.create_default_context()
                with smtplib.SMTP(self.config.host, self.config.port) as server:
                    server.ehlo()
                    server.starttls(context=context)
                    server.ehlo()
                    server.login(self.config.username, self.config.password)
                    recipients = [to_email]
                    if cc_email:
                        recipients.append(cc_email)
                    server.sendmail(self.config.from_email, recipients, msg.as_string())
            else:
                with smtplib.SMTP(self.config.host, self.config.port) as server:
                    server.login(self.config.username, self.config.password)
                    recipients = [to_email]
                    if cc_email:
                        recipients.append(cc_email)
                    server.sendmail(self.config.from_email, recipients, msg.as_string())

            return EmailResult(
                success=True,
                message_id=msg['Message-ID']
            )

        except smtplib.SMTPAuthenticationError as e:
            return EmailResult(
                success=False,
                error=f"SMTP authentication failed: {str(e)}"
            )
        except smtplib.SMTPRecipientsRefused as e:
            return EmailResult(
                success=False,
                error=f"Recipient refused: {str(e)}"
            )
        except smtplib.SMTPException as e:
            return EmailResult(
                success=False,
                error=f"SMTP error: {str(e)}"
            )
        except Exception as e:
            return EmailResult(
                success=False,
                error=f"Unexpected error: {str(e)}"
            )

    def _build_subject(self, reference_number: str, severity: str) -> str:
        """Build email subject line."""
        severity_label = {
            'stage_1_minor': 'Minor',
            'stage_2_moderate': 'Moderate',
            'stage_3_severe': 'URGENT - Severe'
        }.get(severity, 'Moderate')

        return f"[{severity_label}] Pothole Complaint - Ref: {reference_number}"

    def _build_body(
        self,
        reference_number: str,
        location_summary: str,
        severity: str
    ) -> str:
        """Build HTML email body."""
        severity_color = {
            'stage_1_minor': '#27ae60',
            'stage_2_moderate': '#f39c12',
            'stage_3_severe': '#e74c3c'
        }.get(severity, '#f39c12')

        severity_text = {
            'stage_1_minor': 'Minor',
            'stage_2_moderate': 'Moderate',
            'stage_3_severe': 'Severe'
        }.get(severity, 'Moderate')

        return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background: #1a5276; color: white; padding: 20px; text-align: center; }}
        .content {{ padding: 20px; background: #f9f9f9; }}
        .severity {{ display: inline-block; padding: 5px 15px; border-radius: 20px;
                    background: {severity_color}; color: white; font-weight: bold; }}
        .reference {{ font-size: 18px; font-weight: bold; color: #1a5276; }}
        .footer {{ padding: 15px; text-align: center; font-size: 12px; color: #7f8c8d; }}
        .hindi {{ font-family: 'Noto Sans Devanagari', Arial, sans-serif; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h2>Pothole Complaint Notification</h2>
            <p class="hindi">गड्ढा शिकायत अधिसूचना</p>
        </div>

        <div class="content">
            <p>Dear Sir/Madam,</p>
            <p class="hindi">प्रिय महोदय/महोदया,</p>

            <p>A pothole has been detected and reported through the automated Pothole Detection System.
            Please find the complete complaint details in the attached PDF document.</p>

            <p class="hindi">स्वचालित गड्ढा पहचान प्रणाली के माध्यम से एक गड्ढे का पता चला है और रिपोर्ट किया गया है।
            कृपया संलग्न PDF दस्तावेज़ में पूर्ण शिकायत विवरण देखें।</p>

            <table style="width: 100%; margin: 20px 0;">
                <tr>
                    <td style="padding: 10px; background: #eee;"><strong>Reference Number:</strong></td>
                    <td style="padding: 10px;" class="reference">{reference_number}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; background: #eee;"><strong>Location:</strong></td>
                    <td style="padding: 10px;">{location_summary}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; background: #eee;"><strong>Severity:</strong></td>
                    <td style="padding: 10px;"><span class="severity">{severity_text}</span></td>
                </tr>
            </table>

            <p><strong>Action Required:</strong> Please review the attached complaint and take necessary
            action to repair the reported pothole.</p>

            <p class="hindi"><strong>आवश्यक कार्रवाई:</strong> कृपया संलग्न शिकायत की समीक्षा करें और
            रिपोर्ट किए गए गड्ढे की मरम्मत के लिए आवश्यक कार्रवाई करें।</p>

            <p>Thank you for your attention to this matter.</p>
            <p class="hindi">इस मामले पर ध्यान देने के लिए धन्यवाद।</p>
        </div>

        <div class="footer">
            <p>This is an automated email from the Pothole Detection System.</p>
            <p>For queries, please quote reference number: <strong>{reference_number}</strong></p>
            <hr style="border: none; border-top: 1px solid #ddd; margin: 10px 0;">
            <p>यह गड्ढा पहचान प्रणाली से एक स्वचालित ईमेल है।</p>
        </div>
    </div>
</body>
</html>
"""


def send_complaint_email(
    to_email: str,
    reference_number: str,
    pdf_bytes: bytes,
    location_summary: str,
    severity: str
) -> Tuple[bool, Optional[str]]:
    """
    Convenience function to send complaint email.

    Returns:
        Tuple of (success, error_message)
    """
    submitter = EmailSubmitter()
    result = submitter.send_complaint(
        to_email=to_email,
        reference_number=reference_number,
        pdf_attachment=pdf_bytes,
        location_summary=location_summary,
        severity=severity
    )
    return result.success, result.error
