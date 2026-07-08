import uuid
import io
import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from dotenv import load_dotenv

from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from sqlalchemy.orm import Session

from backend.database import init_db, get_db, User, Vault, SessionLocal
from backend.vault import encrypt_file, decrypt_file
from backend.visual_crypto import generate_shares, reveal_secret_from_photo, reveal_secret
from backend.auth import (
    hash_password, verify_password,
    create_access_token, decode_token, oauth2_scheme,
    validate_email, validate_password_strength,
    check_lockout, record_failed_attempt, reset_failed_attempts,
)
from backend.heartbeat import start_scheduler, INACTIVE_DISPLAY_SECONDS

load_dotenv()
limiter = Limiter(key_func=get_remote_address, default_limits=[])

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    start_scheduler(SessionLocal)
    yield

app = FastAPI(title="GhostVault API", version="2.0.0", lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501"],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"]        = "DENY"
    response.headers["X-XSS-Protection"]       = "1; mode=block"
    response.headers["Referrer-Policy"]        = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none';"
    )
    response.headers["Cache-Control"] = "no-store"
    return response


MAX_VAULT_FILE_BYTES  = 50 * 1024 * 1024  
MAX_COVER_PHOTO_BYTES = 10 * 1024 * 1024
ALLOWED_PHOTO_TYPES   = {"image/jpeg", "image/png", "image/jpg"}


def _current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    user_id = decode_token(token)
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(401, "User not found.")
    return user


@app.post("/auth/register")
@limiter.limit("3/minute")
def register(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    beneficiary_email: str = Form(...),
    db: Session = Depends(get_db),
):
    email             = validate_email(email)
    beneficiary_email = validate_email(beneficiary_email)
    validate_password_strength(password)

    if db.query(User).filter(User.email == email).first():
        raise HTTPException(400, "Email already registered.")

    if email == beneficiary_email:
        raise HTTPException(400, "Beneficiary must be a different email address.")

    user = User(
        id=str(uuid.uuid4()),
        email=email,
        hashed_password=hash_password(password),
        beneficiary_email=beneficiary_email,
    )
    db.add(user)
    db.commit()
    return {"message": "Registered successfully.", "user_id": user.id}


@app.post("/auth/login")
@limiter.limit("5/minute")
def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    email = validate_email(email)
    user  = db.query(User).filter(User.email == email).first()

    if not user:
        raise HTTPException(401, "Invalid credentials.")

    check_lockout(user)

    if not verify_password(password, user.hashed_password):
        record_failed_attempt(user, db)
        raise HTTPException(401, "Invalid credentials.")

    reset_failed_attempts(user, db)
    user.last_checkin = datetime.utcnow()
    user.alert_sent   = False
    db.commit()

    token = create_access_token(user.id)
    return {
        "access_token": token,
        "token_type":   "bearer",
        "last_checkin": user.last_checkin.isoformat(),
    }


@app.post("/vault/create")
@limiter.limit("10/minute")
async def create_vault(
    request: Request,
    file: UploadFile = File(...),
    cover_photo: UploadFile = File(None),
    user_password: str = Form(None),        
    current_user: User = Depends(_current_user),
    db: Session = Depends(get_db),
):
    contents = await file.read()
    if len(contents) > MAX_VAULT_FILE_BYTES:
        raise HTTPException(413, "File too large. Maximum allowed size is 50 MB.")
    if len(contents) == 0:
        raise HTTPException(400, "File is empty.")

    cover_photo_bytes = None
    has_cover = False
    if cover_photo and cover_photo.filename:
        if cover_photo.content_type not in ALLOWED_PHOTO_TYPES:
            raise HTTPException(415, "Cover photo must be JPEG or PNG.")
        cover_photo_bytes = await cover_photo.read()
        if len(cover_photo_bytes) > MAX_COVER_PHOTO_BYTES:
            raise HTTPException(413, "Cover photo too large. Maximum 10 MB.")
        if len(cover_photo_bytes) == 0:
            cover_photo_bytes = None
        else:
            has_cover = True

    if user_password and len(user_password) >= 4:
        vc_password = user_password
    else:
        vc_password = _generate_password()

    share_a_png, share_b_png = generate_shares(vc_password, cover_photo_bytes)

    enc = encrypt_file(contents, vc_password)

    vc_password = "0" * len(vc_password)
    del vc_password

    vault = Vault(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        encrypted_data=enc["ciphertext"],
        nonce=enc["nonce"],
        tag=enc["tag"],
        salt=enc["salt"],
        share_a=share_a_png,
        has_cover_photo=has_cover,
        filename=file.filename,
    )
    db.add(vault)
    
    current_user.last_checkin = datetime.utcnow()
    
    db.commit()

    return StreamingResponse(
        io.BytesIO(share_b_png),
        media_type="image/png",
        headers={
            "X-Vault-ID": vault.id,
            "Content-Disposition": f'attachment; filename="share_b_{vault.id[:8]}.png"',
            "X-Has-Cover-Photo": str(has_cover).lower(),
        }
    )

@app.delete("/vault/{vault_id}")
def delete_vault(
    vault_id: str,
    current_user: User = Depends(_current_user),
    db: Session = Depends(get_db),
):
    if not vault_id or len(vault_id) > 64:
        raise HTTPException(400, "Invalid vault ID.")
    vault = db.query(Vault).filter(
        Vault.id == vault_id, Vault.user_id == current_user.id
    ).first()
    if not vault:
        raise HTTPException(404, "Vault not found.")
    db.delete(vault)
    db.commit()
    return {"message": "Vault deleted."}
@app.post("/vault/release-verify")
@limiter.limit("5/minute")
def verify_release_otp(
    request: Request,
    vault_id: str = Form(...),
    otp: str = Form(...),
    db: Session = Depends(get_db),
):
    from backend.database import BeneficiaryRelease
    release = db.query(BeneficiaryRelease).filter(BeneficiaryRelease.vault_id == vault_id).first()
    if not release:
        raise HTTPException(404, "No release requested for this vault.")
    if release.verified:
        raise HTTPException(400, "Already verified.")
    if datetime.utcnow() > release.expires_at:
        raise HTTPException(400, "OTP expired.")
    if otp.strip() != release.otp_code:
        raise HTTPException(400, "Incorrect OTP.")

    release.verified = True
    vault = db.query(Vault).filter(Vault.id == vault_id).first()
    owner = db.query(User).filter(User.id == vault.user_id).first()
    
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.base import MIMEBase
    from email.mime.text import MIMEText
    from email import encoders
    
    SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_PASS = os.getenv("SMTP_PASS", "")

    msg = MIMEMultipart()
    msg["From"]    = SMTP_USER
    msg["To"]      = owner.beneficiary_email
    msg["Subject"] = "🗝️ GhostVault — Your Share A Key"

    msg.attach(MIMEText(
        f"Your OTP was verified.\n\nAttached is Share A for Vault: {vault_id}\n\nGo to the Decrypt page and overlay your Share B to unlock the vault.",
        "plain"
    ))

    part = MIMEBase("application", "octet-stream")
    part.set_payload(vault.share_a)
    encoders.encode_base64(part)
    part.add_header("Content-Disposition", 'attachment; filename="share_a.png"')
    msg.attach(part)

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as srv:
            srv.starttls()
            srv.login(SMTP_USER, SMTP_PASS)
            srv.sendmail(SMTP_USER, owner.beneficiary_email, msg.as_string())
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(500, f"Failed to email Share A: {e}")

    return {"message": "Share A emailed successfully."}


@app.get("/vault/list")
def list_vaults(current_user: User = Depends(_current_user), db: Session = Depends(get_db)):
    from backend.database import BeneficiaryRelease
    vaults = db.query(Vault).filter(Vault.user_id == current_user.id).order_by(Vault.created_at.desc()).all()
    res = []
    for v in vaults:
        release = db.query(BeneficiaryRelease).filter(BeneficiaryRelease.vault_id == v.id).first()
        share_a_sent = release.verified if release else False
        res.append(
            {
                "vault_id":       v.id,
                "filename":       v.filename,
                "created_at":     v.created_at.isoformat(),
                "has_cover_photo": v.has_cover_photo,
                "otp_sent":       v.released,
                "share_a_sent":   share_a_sent,
                "accessed":       v.accessed,
            }
        )
    return res


@app.post("/vault/decrypt")
@limiter.limit("10/minute")
def decrypt_vault(
    request: Request,
    vault_id: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    if not vault_id or len(vault_id) > 64:
        raise HTTPException(400, "Invalid vault ID.")
    if not password or len(password) > 64:
        raise HTTPException(400, "Invalid password.")

    vault = db.query(Vault).filter(Vault.id == vault_id).first()
    if not vault:
        raise HTTPException(404, "Vault not found.")
        
    vault.accessed = True
    db.commit()

    try:
        plaintext = decrypt_file(
            ciphertext=vault.encrypted_data,
            nonce=vault.nonce,
            tag=vault.tag,
            salt=vault.salt,
            password=password,
        )
    except ValueError:
        raise HTTPException(403, "Wrong password or corrupted vault.")

    return StreamingResponse(
        io.BytesIO(plaintext),
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{vault.filename}"'},
    )


@app.post("/vault/reveal")
async def reveal_vault(
    request: Request,
    vault_id: str = Form(...),
    share_b: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not vault_id or len(vault_id) > 64:
        raise HTTPException(400, "Invalid vault ID.")

    vault = db.query(Vault).filter(Vault.id == vault_id).first()
    if not vault:
        raise HTTPException(404, "Vault not found.")

    share_b_bytes = await share_b.read()
    if len(share_b_bytes) == 0:
        raise HTTPException(400, "Share B file is empty.")
        
    vault.accessed = True
    db.commit()

    try:
        if vault.has_cover_photo:
            revealed_png = reveal_secret_from_photo(vault.share_a, share_b_bytes)
        else:
            import numpy as np
            from PIL import Image
            bits = reveal_secret(vault.share_a, share_b_bytes)
            pixel_arr = ((1 - bits) * 255).astype("uint8")
            img = Image.fromarray(pixel_arr, mode="L").resize(
                (pixel_arr.shape[1] * 4, pixel_arr.shape[0] * 4), Image.NEAREST
            )
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            revealed_png = buf.getvalue()
    except Exception as e:
        raise HTTPException(400, f"Could not process shares: {e}")

    return StreamingResponse(
        io.BytesIO(revealed_png),
        media_type="image/png",
        headers={"Content-Disposition": 'attachment; filename="revealed_password.png"'},
    )


@app.get("/heartbeat/status")
def heartbeat_status(
    current_user: User = Depends(_current_user),
    db: Session = Depends(get_db),
):
    seconds_left = INACTIVE_DISPLAY_SECONDS - int(
        (datetime.utcnow() - current_user.last_checkin).total_seconds()
    )
    return {
        "last_checkin":          current_user.last_checkin.isoformat(),
        "seconds_until_release": max(0, seconds_left),
        "alert_sent":            current_user.alert_sent,
        "account_locked":        (
            current_user.locked_until is not None
            and datetime.utcnow() < current_user.locked_until
        ),
    }


def _generate_password(length: int = 8) -> str:
    import secrets
    import string
    alphabet = string.ascii_letters + string.digits + string.punctuation
    alphabet = "".join(c for c in alphabet if c not in "'\"`\\<>&;|")
    return "".join(secrets.choice(alphabet) for _ in range(length))

@app.post("/heartbeat/ping")
def heartbeat_ping(
    current_user: User = Depends(_current_user),
    db: Session = Depends(get_db),
):
    current_user.last_checkin = datetime.utcnow()
    current_user.alert_sent   = False
    db.commit()
    return {"status": "ok", "last_checkin": current_user.last_checkin.isoformat()}


@app.post("/auth/send-otp")
@limiter.limit("3/minute")
def send_otp(
    request: Request,
    current_user: User = Depends(_current_user),
    db: Session = Depends(get_db),
):
    import random
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    import os as _os

    otp = str(random.randint(100000, 999999))
    current_user.otp_code       = otp
    current_user.otp_expires_at = datetime.utcnow() + timedelta(minutes=10)
    db.commit()

    smtp_host = _os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(_os.getenv("SMTP_PORT", 587))
    smtp_user = _os.getenv("SMTP_USER", "")
    smtp_pass = _os.getenv("SMTP_PASS", "")

    msg = MIMEMultipart()
    msg["From"]    = smtp_user
    msg["To"]      = current_user.email
    msg["Subject"] = "GhostVault — Your Profile Change OTP"
    msg.attach(MIMEText(
        f"Your one-time code is: {otp}\n\nValid for 10 minutes. Do not share it.",
        "plain"
    ))
    try:
        with smtplib.SMTP(smtp_host, smtp_port) as srv:
            srv.starttls()
            srv.login(smtp_user, smtp_pass)
            srv.sendmail(smtp_user, current_user.email, msg.as_string())
    except Exception as e:
        raise HTTPException(500, f"Failed to send OTP email: {e}")

    return {"message": f"OTP sent to {current_user.email}."}


@app.post("/auth/update-profile")
@limiter.limit("5/minute")
def update_profile(
    request: Request,
    otp:          str = Form(...),
    new_email:    str = Form(None),
    new_password: str = Form(None),
    current_user: User = Depends(_current_user),
    db: Session = Depends(get_db),
):
    """Verify OTP then apply email / password updates."""
    if not current_user.otp_code or not current_user.otp_expires_at:
        raise HTTPException(400, "No OTP requested. Please request one first.")
    if datetime.utcnow() > current_user.otp_expires_at:
        raise HTTPException(400, "OTP has expired. Please request a new one.")
    if otp.strip() != current_user.otp_code:
        raise HTTPException(400, "Incorrect OTP.")

    current_user.otp_code       = None
    current_user.otp_expires_at = None

    if new_email:
        new_email = validate_email(new_email)
        existing = db.query(User).filter(User.email == new_email).first()
        if existing and existing.id != current_user.id:
            raise HTTPException(400, "Email already in use.")
        current_user.email = new_email

    if new_password:
        validate_password_strength(new_password)
        current_user.hashed_password = hash_password(new_password)

    db.commit()
    return {"message": "Profile updated successfully."}