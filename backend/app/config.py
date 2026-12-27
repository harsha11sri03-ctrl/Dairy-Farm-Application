import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    MONGO_URI: str = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017")
    DB_NAME: str = os.getenv("DB_NAME", "milk_dairy_farm")
    JWT_SECRET: str = os.getenv(
        "JWT_SECRET", "puremeadow-dairy-super-secret-jwt-key-2026-change-in-prod"
    )
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = int(os.getenv("JWT_EXPIRE_HOURS", "24"))
    UPI_ID: str = os.getenv("UPI_ID", "puremeadow@upi")
    UPI_MERCHANT_NAME: str = os.getenv("UPI_MERCHANT_NAME", "PureMeadow Dairy Farm")
    PAYMENT_WEBHOOK_SECRET: str = os.getenv("PAYMENT_WEBHOOK_SECRET", "puremeadow-webhook-secret-change-in-prod")
    ENABLE_PAYMENT_SIMULATION: bool = os.getenv("ENABLE_PAYMENT_SIMULATION", "true").lower() == "true"

    # Email notifications (SMTP — Gmail / Outlook / any SMTP provider)
    SMTP_HOST: str = os.getenv("SMTP_HOST", "")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASS: str = os.getenv("SMTP_PASS", "")
    SMTP_FROM: str = os.getenv("SMTP_FROM", "")

    # Mobile SMS / WhatsApp notifications (Twilio)
    TWILIO_ACCOUNT_SID: str = os.getenv("TWILIO_ACCOUNT_SID", "")
    TWILIO_AUTH_TOKEN: str = os.getenv("TWILIO_AUTH_TOKEN", "")
    TWILIO_FROM_NUMBER: str = os.getenv("TWILIO_FROM_NUMBER", "")

    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:4200,http://127.0.0.1:4200"
        ).split(",")
        if origin.strip()
    ]


settings = Settings()
