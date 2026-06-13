"""Claude 决策大脑封装。

提供两类能力：
  - draft_reply(): 给一条买家消息/review 生成回复草稿 + 风险评分
  - complete():    通用文本生成（用于报表洞察等）

无 ANTHROPIC_API_KEY 时回退到规则实现，方便离线跑通闭环。
模型用法遵循 claude-api 规范：messages.create + 默认 claude-opus-4-8。
"""

from __future__ import annotations

import json

from ..config import Settings


class LLMClient:
    def __init__(self, settings: Settings) -> None:
        self.s = settings
        self._client = None
        if settings.llm_enabled:
            import anthropic

            self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    # ------------------------------------------------------------------ #
    # 客服：生成回复草稿
    # ------------------------------------------------------------------ #
    def draft_reply(self, *, kind: str, product_title: str, rating: int | None,
                    buyer_name: str, content: str) -> dict:
        """返回 {"reply": str, "risk_score": float, "reasoning": str}。

        risk_score(0-1)：越高代表越敏感（退款/差评/投诉/法律），越需要人工复核。
        """
        if self._client is None:
            return self._draft_reply_fallback(kind, rating, buyer_name, content)

        system = (
            "你是一名专业的亚马逊店铺客服。为买家消息或评价撰写简洁、友好、"
            "专业的英文回复（亚马逊买家以英文为主）。严格遵守亚马逊政策："
            "不索取站外联系方式、不承诺现金返还换好评、不索要修改评价。"
            "同时评估该消息的敏感度风险分(0-1)：涉及退款、破损、差评、投诉、"
            "安全或法律问题的给高分。只输出 JSON。"
        )
        user = (
            f"类型: {kind}\n商品: {product_title}\n评分: {rating}\n"
            f"买家: {buyer_name}\n内容: {content}\n\n"
            '输出 JSON: {"reply": "...", "risk_score": 0.0, "reasoning": "..."}'
        )
        try:
            resp = self._client.messages.create(
                model=self.s.agent_model,
                max_tokens=1024,
                system=system,
                messages=[{"role": "user", "content": user}],
                output_config={
                    "format": {
                        "type": "json_schema",
                        "schema": {
                            "type": "object",
                            "properties": {
                                "reply": {"type": "string"},
                                "risk_score": {"type": "number"},
                                "reasoning": {"type": "string"},
                            },
                            "required": ["reply", "risk_score", "reasoning"],
                            "additionalProperties": False,
                        },
                    }
                },
            )
            text = next((b.text for b in resp.content if b.type == "text"), "{}")
            data = json.loads(text)
            data["risk_score"] = float(data.get("risk_score", 0.5))
            return data
        except Exception as exc:  # 网络/额度/解析失败时退回规则，保证不阻塞
            fb = self._draft_reply_fallback(kind, rating, buyer_name, content)
            fb["reasoning"] += f"（LLM 调用失败，已回退: {exc}）"
            return fb

    # ------------------------------------------------------------------ #
    # 通用补全（报表洞察）
    # ------------------------------------------------------------------ #
    def complete(self, prompt: str, *, system: str = "", max_tokens: int = 1024) -> str:
        if self._client is None:
            return ""  # 无 LLM 时由调用方自行用结构化数据兜底
        try:
            resp = self._client.messages.create(
                model=self.s.agent_model,
                max_tokens=max_tokens,
                system=system or "你是一名资深亚马逊运营分析师，用简洁中文给出可执行洞察。",
                messages=[{"role": "user", "content": prompt}],
            )
            return next((b.text for b in resp.content if b.type == "text"), "")
        except Exception:
            return ""

    # ------------------------------------------------------------------ #
    # 规则回退
    # ------------------------------------------------------------------ #
    @staticmethod
    def _draft_reply_fallback(kind: str, rating: int | None,
                              buyer_name: str, content: str) -> dict:
        low = content.lower()
        sensitive = any(w in low for w in (
            "refund", "broken", "damaged", "dent", "defect", "return",
            "disappointed", "wrong", "missing", "lawsuit", "complaint",
        ))
        negative_review = kind == "review" and (rating is not None and rating <= 3)
        risk = 0.7 if (sensitive or negative_review) else 0.2

        if negative_review or sensitive:
            reply = (
                f"Hi {buyer_name}, thank you for your feedback and we're truly sorry "
                "for the trouble. We'd like to make this right — our team will follow up "
                "to arrange a replacement or solution. We appreciate your patience."
            )
        elif kind == "review":
            reply = (
                f"Hi {buyer_name}, thank you so much for the kind review — "
                "we're thrilled you're enjoying the product!"
            )
        else:
            reply = (
                f"Hi {buyer_name}, thanks for reaching out! "
                "Happy to help — could you share a bit more detail so we can assist quickly?"
            )
        return {"reply": reply, "risk_score": risk,
                "reasoning": "规则回退：基于关键词与评分估算敏感度。"}
