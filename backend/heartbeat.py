import smtplib
import os
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email import encoders
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session

SMTP_HOST     = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT     = int(os.getenv("SMTP_PORT", 587))
SMTP_USER     = os.getenv("SMTP_USER", "adithiyaadilip@gmail.com")
SMTP_PASS     = os.getenv("SMTP_PASS", "ixzo lqol kroy apgk")

_timeout_days    = int(os.getenv("TIMEOUT_DAYS", "0"))
_timeout_minutes = int(os.getenv("TIMEOUT_MINUTES", "2"))
if _timeout_days > 0:
    TIMEOUT_SECONDS = _timeout_days * 86400
elif _timeout_minutes > 0:
    TIMEOUT_SECONDS = _timeout_minutes * 60
else:
    TIMEOUT_SECONDS = 60   

INACTIVE_DISPLAY_SECONDS = TIMEOUT_SECONDS   


def _send_unlock_otp(beneficiary_email: str, vault_id: str, otp: str, last_checkin: datetime):
    msg = MIMEMultipart()
    msg["From"]    = SMTP_USER
    msg["To"]      = beneficiary_email
    msg["Subject"] = "GhostVault — You Have Received a Digital Inheritance"

    from datetime import timezone
    local_checkin = last_checkin.replace(tzinfo=timezone.utc).astimezone(tz=None)
    time_str = local_checkin.strftime('%Y-%m-%d %H:%M:%S') + " (Local Time)"

    body = f"""
Hello,

The owner of a GhostVault has been inactive and their heartbeat timer expired.
Their last active check-in was on {time_str}.
You have been designated as the beneficiary of their digital vault.

To unlock the vault and retrieve your Share A key image:

  1. Open the GhostVault app at {os.getenv('API_URL', 'http://localhost:8501')}
  2. Click "Decrypt Vault" -> "Beneficiary Portal"
  3. Enter Vault ID: {vault_id}
  4. Enter this secure OTP: {otp}

Once verified, Share A will be emailed to you immediately.

This message was generated automatically by GhostVault.
"""
    msg.attach(MIMEText(body, "plain"))

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.sendmail(SMTP_USER, beneficiary_email, msg.as_string())

    print(f"[Heartbeat] Release OTP emailed to {beneficiary_email} for vault {vault_id}")


def check_all_users(SessionLocal):
    db: Session = SessionLocal()
    try:
        from backend.database import User, Vault, BeneficiaryRelease
        import random

        cutoff = datetime.utcnow() - timedelta(seconds=TIMEOUT_SECONDS)
        timed_out_users = (
            db.query(User)
            .filter(User.last_checkin < cutoff)
            .all()
        )

        for user in timed_out_users:
            vaults = db.query(Vault).filter(Vault.user_id == user.id, Vault.released == False).all()
            for vault in vaults:
                otp = str(random.randint(100000, 999999))
                
                release = BeneficiaryRelease(
                    vault_id=vault.id,
                    otp_code=otp,
                    expires_at=datetime.utcnow() + timedelta(days=7)  
                )
                db.add(release)
                
                try:
                    _send_unlock_otp(user.beneficiary_email, vault.id, otp, user.last_checkin)
                    vault.released = True  
                    db.commit()
                    print(f"[Heartbeat] Initiated release for {vault.id} to {user.beneficiary_email}")
                except Exception as e:
                    import traceback
                    print(f"[Heartbeat] OTP Email FAILED for vault {vault.id}: {e}")
                    db.rollback()

    finally:
        db.close()


def start_scheduler(SessionLocal):
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        func=lambda: check_all_users(SessionLocal),
        trigger="interval",
        seconds=30,
        id="heartbeat_checker"
    )
    scheduler.start()
    print("[Heartbeat] Scheduler started — checking every 30 seconds.")
    return scheduler