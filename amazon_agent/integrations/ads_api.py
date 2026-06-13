"""真实 Amazon Advertising API 客户端骨架。

鉴权与 SP-API 类似（LWA），但需单独申请 Advertising API 权限并选定 profileId。
关键端点（Sponsored Products v3）：
  - POST /sp/campaigns/list
  - POST /sp/keywords/list
  - PUT  /sp/keywords           (改竞价)
  - POST /sp/negativeKeywords   (加否定词)
  - POST /reporting/reports     (拉广告效果报表)

所有请求头需带 Amazon-Advertising-API-ClientId 与 Amazon-Advertising-API-Scope(=profileId)。
"""

from __future__ import annotations

from ..config import Settings
from ..models import AdCampaign
from .base import AdsClient


class AdvertisingApiClient(AdsClient):
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def list_campaigns(self) -> list[AdCampaign]:
        raise NotImplementedError(
            "Advertising API 接入未实现。请先申请广告 API 权限并配置 profileId，"
            "然后用 /sp/campaigns/list + /sp/keywords/list + reporting 组装数据。"
        )

    def update_keyword_bid(self, keyword_id: str, new_bid: float) -> str:
        raise NotImplementedError("TODO: PUT /sp/keywords 更新 bid")

    def add_negative_keyword(self, campaign_id: str, text: str) -> str:
        raise NotImplementedError("TODO: POST /sp/negativeKeywords")
