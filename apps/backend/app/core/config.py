from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "PERC API"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"

    database_url: str = "sqlite:///./perc_local.db"
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""
    supabase_jwt_audience: str = ""
    supabase_allow_hs256: bool = False

    cors_origins: str = "http://localhost:5173,http://localhost:8081,http://localhost:19006"

    # Configurable analytics thresholds (Section 7)
    min_attempts_for_classification: int = 5
    mastery_strong_min: float = 80.0
    mastery_developing_min: float = 60.0
    mastery_improvement_min: float = 40.0
    chapter_mastery_passing_pct: float = 80.0

    # Gemini AI integration (backend-only secrets)
    # 6 slots for Student AI Doubt Solver + 4 slots for Admin Question Generator
    # (also supports optional comma-separated *_FALLBACKS for backward compatibility)
    gemini_api_key: str = ""
    gemini_api_key_2: str = ""
    gemini_api_key_3: str = ""
    gemini_api_key_4: str = ""
    gemini_api_key_5: str = ""
    gemini_api_key_6: str = ""
    gemini_api_key_fallback: str = ""
    gemini_api_key_fallbacks: str = ""
    gemini_question_gen_api_key: str = ""
    gemini_question_gen_api_key_2: str = ""
    gemini_question_gen_api_key_3: str = ""
    gemini_question_gen_api_key_4: str = ""
    gemini_question_gen_api_key_fallback: str = ""
    gemini_question_gen_api_key_fallbacks: str = ""
    gemini_teacher_api_key: str = ""
    gemini_model: str = "gemini-3.1-flash-lite"
    gemini_timeout_seconds: int = 25
    ai_doubt_rate_limit_per_hour: int = 20
    ai_doubt_max_context_messages: int = 12
    ai_doubt_max_message_length: int = 1500

    @staticmethod
    def _collect_keys(*raw_values: str) -> List[str]:
        collected: List[str] = []
        for raw in raw_values:
            if not raw:
                continue
            for part in raw.split(","):
                cleaned = part.strip()
                if cleaned and cleaned not in collected:
                    collected.append(cleaned)
        return collected

    def student_gemini_keys(self) -> List[str]:
        return self._collect_keys(
            self.gemini_api_key,
            self.gemini_api_key_2,
            self.gemini_api_key_3,
            self.gemini_api_key_4,
            self.gemini_api_key_5,
            self.gemini_api_key_6,
            self.gemini_api_key_fallback,
            self.gemini_api_key_fallbacks,
        )

    def admin_qgen_gemini_keys(self) -> List[str]:
        return self._collect_keys(
            self.gemini_question_gen_api_key,
            self.gemini_question_gen_api_key_2,
            self.gemini_question_gen_api_key_3,
            self.gemini_question_gen_api_key_4,
            self.gemini_question_gen_api_key_fallback,
            self.gemini_question_gen_api_key_fallbacks,
        )

    # Gmail SMTP OTP configuration for sensitive admin actions (backend-only secrets)
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_app_password: str = ""
    smtp_from_email: str = ""
    admin_otp_ttl_seconds: int = 600

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
