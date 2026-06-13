"""LLM 层：封装 Claude 调用。无 API key 时自动回退到内置规则，保证可离线演示。"""

from .client import LLMClient

__all__ = ["LLMClient"]
