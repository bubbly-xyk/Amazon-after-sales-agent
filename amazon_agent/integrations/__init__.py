"""集成层：把亚马逊官方 API 封装成统一接口。

- `base.py`  定义抽象接口（StoreClient / AdsClient）
- `mock.py`  无需任何授权即可运行的模拟实现
- `spapi.py` / `ads_api.py`  真实 API 的骨架，待拿到开发者权限后填充

通过 `get_clients()` 按配置选择 mock 或 live。
"""

from __future__ import annotations

from ..config import Settings, get_settings
from .base import AdsClient, StoreClient


def get_clients(settings: Settings | None = None) -> tuple[StoreClient, AdsClient]:
    settings = settings or get_settings()
    if settings.use_live_api:
        from .ads_api import AdvertisingApiClient
        from .spapi import SpApiClient

        return SpApiClient(settings), AdvertisingApiClient(settings)

    from .mock import MockAdsClient, MockStoreClient

    return MockStoreClient(), MockAdsClient()
