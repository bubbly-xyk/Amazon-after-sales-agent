"""全局配置。从环境变量 / .env 读取，缺省时回落到适合 mock 离线运行的默认值。"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # ---- LLM ----
    anthropic_api_key: str = ""
    agent_model: str = "claude-opus-4-8"

    # ---- 数据源 ----
    data_source: str = "mock"  # "mock" | "live"

    # ---- 护栏阈值 ----
    max_price_change_pct: float = 0.15
    max_bid_change_pct: float = 0.25
    cs_auto_reply_risk_threshold: float = 0.4

    # ---- SP-API ----
    spapi_refresh_token: str = ""
    spapi_lwa_client_id: str = ""
    spapi_lwa_client_secret: str = ""
    spapi_marketplace_id: str = "ATVPDKIKX0DER"
    spapi_region: str = "na"

    # ---- Advertising API ----
    ads_refresh_token: str = ""
    ads_client_id: str = ""
    ads_client_secret: str = ""
    ads_profile_id: str = ""

    @property
    def llm_enabled(self) -> bool:
        """是否能调用真正的 Claude（否则用规则回退）。"""
        return bool(self.anthropic_api_key)

    @property
    def use_live_api(self) -> bool:
        return self.data_source.lower() == "live"


@lru_cache
def get_settings() -> Settings:
    return Settings()
