import os
from pathlib import Path
from dotenv import load_dotenv


class Config:
    """Configuration management for Tecis WhatsApp Agent."""

    def __init__(self):
        """Initialize configuration by loading environment variables."""
        # Load .env file if it exists
        env_path = Path(__file__).parent.parent / ".env"
        if env_path.exists():
            load_dotenv(env_path)

        # Claude API Configuration
        self.CLAUDE_API_KEY = os.getenv("CLAUDE_API_KEY", "")

        # Twilio WhatsApp Configuration
        self.TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
        self.TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
        self.TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "")

        # Flask Configuration
        self.FLASK_ENV = os.getenv("FLASK_ENV", "development")
        self.FLASK_PORT = int(os.getenv("FLASK_PORT", "5000"))
        self.DEBUG = self.FLASK_ENV == "development"

        # Task Storage Configuration
        self.TASK_STORAGE = os.getenv("TASK_STORAGE", "json")
        self.TASK_FILE_PATH = os.getenv("TASK_FILE_PATH", "./data/tasks.json")

        # Customer Whitelist Configuration
        self.CUSTOMER_WHITELIST_FILE = os.getenv(
            "CUSTOMER_WHITELIST_FILE", "./data/bestandskunden.json"
        )

        # Knowledge Base Path
        self.KB_PATH = os.getenv("KB_PATH", "./kb")

    def validate(self):
        """Validate that required configuration is present."""
        required_vars = [
            "CLAUDE_API_KEY",
            "TWILIO_ACCOUNT_SID",
            "TWILIO_AUTH_TOKEN",
            "TWILIO_WHATSAPP_FROM",
        ]
        missing = [var for var in required_vars if not getattr(self, var)]
        if missing:
            raise ValueError(
                f"Missing required environment variables: {', '.join(missing)}"
            )


# Create singleton instance
config = Config()
