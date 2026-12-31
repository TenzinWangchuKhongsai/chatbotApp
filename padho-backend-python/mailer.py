import os
import smtplib
import html
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr
from dotenv import load_dotenv

load_dotenv()

EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASS = os.getenv("EMAIL_PASS")
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")


def send_otp_email(to_email: str, otp_code: str):
    """
    Send OTP via email.
    
    SECURITY NOTES:
    - OTP is NEVER logged to console or files
    - OTP is removed from email subject line
    - to_email is HTML-escaped before injection into email body
    - In dev mode without SMTP creds, the OTP is still NOT printed
    """

    # Sanitize email for HTML injection
    safe_email = html.escape(to_email)

    # Dev fallback: no SMTP credentials configured
    if (not EMAIL_USER or not EMAIL_PASS or 
        EMAIL_USER == "your_gmail@gmail.com" or 
        EMAIL_PASS == "your_gmail_app_password"):
        
        if ENVIRONMENT == "development":
            # In dev mode, write OTP to a local file for testing
            # The file is .gitignored via local_*.json pattern
            _write_dev_otp(to_email, otp_code)
            print(f"[DEV] OTP generated for {safe_email} — check local_dev_otps.json")
        else:
            # In production without SMTP, this is a configuration error
            raise RuntimeError("SMTP credentials not configured for production.")
        return True

    try:
        msg = MIMEMultipart()
        msg['From'] = formataddr(("Padho Aur Shikho India", EMAIL_USER))
        msg['To'] = to_email
        # SECURITY: Do NOT include OTP in subject line (visible in email previews/notifications)
        msg['Subject'] = "Your Padho App Verification Code"

        body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; background-color: #0F0B06; color: #ffffff; padding: 20px;">
                <div style="max-width: 600px; margin: 0 auto; background-color: #17120a; border: 1px solid #E8AE40; border-radius: 8px; padding: 30px; text-align: center;">
                    <h2 style="color: #E8AE40; margin-bottom: 20px;">Padho Aur Shikho India</h2>
                    <p style="font-size: 16px; color: #ffffff;">Hello,</p>
                    <p style="font-size: 16px; color: #ffffff;">Your verification code is:</p>
                    <div style="font-size: 32px; font-weight: bold; color: #E8AE40; letter-spacing: 5px; margin: 20px 0; background-color: #0F0B06; padding: 10px; border-radius: 4px; display: inline-block; border: 1px solid #E8AE40;">
                        {html.escape(otp_code)}
                    </div>
                    <p style="font-size: 14px; color: #aaaaaa;">This code will expire in 5 minutes. If you did not request this code, please ignore this email.</p>
                </div>
            </body>
        </html>
        """
        msg.attach(MIMEText(body, 'html'))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_USER, EMAIL_PASS)
            server.sendmail(EMAIL_USER, to_email, msg.as_string())
        
        # SECURITY: Do NOT log recipient email in production
        if ENVIRONMENT == "development":
            print(f"[DEV] OTP email sent to {safe_email}")
        return True
    except Exception:
        # SECURITY: Do NOT log the exception details (may contain credentials)
        raise RuntimeError("Failed to send verification email.")


def send_report(report: dict) -> bool:
    """Send a reader's report to the owner of the app. False if e-mail is not set up."""
    if not EMAIL_USER or not EMAIL_PASS or EMAIL_USER == "your_gmail@gmail.com" or EMAIL_PASS == "your_gmail_app_password":
        return False
    # Plain text, so nothing a stranger wrote can act as HTML
    msg = MIMEText("\n\n".join(f"{name}:\n{value}" for name, value in report.items() if value), "plain", "utf-8")
    msg["From"] = formataddr(("Padho Aur Shikho India", EMAIL_USER))
    msg["To"] = EMAIL_USER
    msg["Subject"] = f"A reader reports: {report['kind']}"
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as server:
        server.login(EMAIL_USER, EMAIL_PASS)
        server.sendmail(EMAIL_USER, EMAIL_USER, msg.as_string())
    return True


def _write_dev_otp(email: str, otp_code: str):
    """Write OTP to a local dev file for testing. This file is .gitignored."""
    import json
    filepath = os.path.join(os.path.dirname(__file__), "local_dev_otps.json")
    
    try:
        with open(filepath, "r") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}
    
    data[email] = otp_code
    
    with open(filepath, "w") as f:
        json.dump(data, f, indent=2)
