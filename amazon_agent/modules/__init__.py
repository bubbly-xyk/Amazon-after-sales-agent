"""业务模块：每个模块把"运营要做的一类事"转成一组 AgentAction。

首发三个模块：
  - customer_service  客服/消息自动回复
  - ppc               PPC 广告优化
  - inventory_reports 库存补货 + 数据报表
"""

from .customer_service import CustomerServiceModule
from .inventory_reports import InventoryReportsModule
from .ppc import PpcModule

__all__ = ["CustomerServiceModule", "PpcModule", "InventoryReportsModule"]
