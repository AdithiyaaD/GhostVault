import os
from sqlalchemy import create_engine, Column, String, DateTime, LargeBinary, Boolean, Integer
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ghostvault.db")

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

_is_sqlite = DATABASE_URL.startswith("sqlite")
_connect_args = {"check_same_thread": False} if _is_sqlite else {}
engine = create_engine(DATABASE_URL, connect_args=_connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id                = Column(String, primary_key=True)           
    email             = Column(String, unique=True, nullable=False)
    hashed_password   = Column(String, nullable=False)
    beneficiary_email = Column(String, nullable=False)
    last_checkin      = Column(DateTime, default=datetime.utcnow)
    alert_sent        = Column(Boolean, default=False)
    created_at        = Column(DateTime, default=datetime.utcnow)
    failed_attempts   = Column(Integer, default=0, nullable=False)
    locked_until      = Column(DateTime, nullable=True)
    otp_code          = Column(String, nullable=True)
    otp_expires_at    = Column(DateTime, nullable=True)


class Vault(Base):
    __tablename__ = "vaults"

    id             = Column(String, primary_key=True)           
    user_id        = Column(String, nullable=False)
    encrypted_data = Column(LargeBinary, nullable=False)        
    nonce          = Column(LargeBinary, nullable=False)        
    tag            = Column(LargeBinary, nullable=False)        
    salt           = Column(LargeBinary, nullable=False)        
    share_a        = Column(LargeBinary, nullable=False)        
    has_cover_photo = Column(Boolean, default=False)            
    filename       = Column(String, nullable=False)
    created_at     = Column(DateTime, default=datetime.utcnow)
    released       = Column(Boolean, default=False)             
    accessed       = Column(Boolean, default=False)             


class BeneficiaryRelease(Base):
    __tablename__ = "beneficiary_releases"

    vault_id   = Column(String, primary_key=True)
    otp_code   = Column(String, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    verified   = Column(Boolean, default=False)


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()