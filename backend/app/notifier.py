import base64
import smtplib
import urllib.parse
import urllib.request
from email.message import EmailMessage
from app.config import settings


def email_configured() -> bool:
    return bool(settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASS)


def sms_configured() -> bool:
    return bool(
        settings.TWILIO_ACCOUNT_SID
        and settings.TWILIO_AUTH_TOKEN
        and settings.TWILIO_FROM_NUMBER
    )


def send_email_notification(to_email: str, subject: str, body: str) -> str:
    """Send email via SMTP when configured; otherwise log safely in demo mode."""
    if not to_email:
        return "skipped_no_email"
    if not email_configured():
        print(f"[NOTIFY:EMAIL-DEMO] To={to_email} | Subject={subject} | {body}")
        return "logged_demo"

    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
        msg["To"] = to_email
        msg.set_content(body)
        msg.add_alternative(
            f"""
            <div style="font-family:Arial,sans-serif;max-width:560px;margin:0 auto;padding:24px;border:1px solid #e9e4d9;border-radius:16px;background:#faf8f3;">
              <h2 style="margin:0 0 8px;color:#0284c7;">Healthy Morning Dairy</h2>
              <h3 style="margin:0 0 12px;color:#0f172a;">{subject}</h3>
              <p style="font-size:15px;line-height:1.6;color:#334155;">{body}</p>
              <hr style="border:none;border-top:1px solid #e9e4d9;margin:20px 0;" />
              <p style="font-size:12px;color:#64748b;margin:0;">Fresh farm-to-doorstep dairy · Thank you for choosing Healthy Morning!</p>
            </div>
            """,
            subtype="html",
        )

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASS)
            server.send_message(msg)
        return "sent"
    except Exception as exc:
        print(f"[NOTIFY:EMAIL-ERROR] To={to_email} | Error={exc}")
        return f"error: {exc}"


def send_sms_notification(to_phone: str, body: str) -> str:
    """Send SMS via Twilio REST API when configured; otherwise log safely in demo mode."""
    if not to_phone:
        return "skipped_no_phone"
    if not sms_configured():
        print(f"[NOTIFY:SMS-DEMO] To={to_phone} | {body}")
        return "logged_demo"

    try:
        clean_phone = "".join(ch for ch in to_phone if ch.isdigit() or ch == "+")
        if not clean_phone.startswith("+") and len(clean_phone) == 10:
            clean_phone = "+91" + clean_phone

        url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json"
        data = urllib.parse.urlencode(
            {
                "From": settings.TWILIO_FROM_NUMBER,
                "To": clean_phone,
                "Body": f"Healthy Morning: {body}",
            }
        ).encode("utf-8")
        creds = f"{settings.TWILIO_ACCOUNT_SID}:{settings.TWILIO_AUTH_TOKEN}".encode("utf-8")
        auth_header = "Basic " + base64.b64encode(creds).decode("ascii")

        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Authorization": auth_header,
                "Content-Type": "application/x-www-form-urlencoded",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10):
            return "sent"
    except Exception as exc:
        print(f"[NOTIFY:SMS-ERROR] To={to_phone} | Error={exc}")
        return f"error: {exc}"


def dispatch_external_notifications(to_email: str, to_phone: str, title: str, message: str) -> dict:
    """Dispatch both Email and SMS in parallel-safe best-effort mode."""
    email_status = send_email_notification(to_email, title, message)
    sms_status = send_sms_notification(to_phone, f"{title} - {message}")
    return {"email_status": email_status, "sms_status": sms_status}
