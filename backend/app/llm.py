"""Claude 客户端封装。

没有配置凭证时 is_available() 返回 False，condition / knowledge 会改走本地规则，
所以不配 API Key 也能完整跑通。
"""
import logging
import os
from typing import TypeVar

import anthropic
from pydantic import BaseModel

log = logging.getLogger(__name__)

MODEL = os.getenv("CAR_RADAR_MODEL", "claude-opus-5")

T = TypeVar("T", bound=BaseModel)

_client: anthropic.Anthropic | None = None


class LLMError(RuntimeError):
    """LLM 不可用或输出无法使用；调用方应降级到本地规则。"""


def is_available() -> bool:
    if os.getenv("CAR_RADAR_DISABLE_LLM") == "1":
        return False
    return bool(os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN"))


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic()
    return _client


def parse(system: str, user: str, output_format: type[T]) -> T:
    """单次调用 + 结构化输出，返回校验过的 pydantic 对象。"""
    try:
        response = _get_client().beta.messages.parse(
            model=MODEL,
            max_tokens=16000,
            # 安全分类器拒绝时，由服务端自动换模型重试
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=system,
            messages=[{"role": "user", "content": user}],
            output_format=output_format,
        )
    except anthropic.AuthenticationError as e:
        raise LLMError("API Key 无效") from e
    except anthropic.RateLimitError as e:
        raise LLMError("请求过于频繁，稍后再试") from e
    except anthropic.APIStatusError as e:
        raise LLMError(f"API 错误 {e.status_code}") from e
    except anthropic.APIConnectionError as e:
        raise LLMError("无法连接 Claude API") from e

    if response.stop_reason == "refusal":
        raise LLMError("模型拒绝了这次请求")
    if response.stop_reason == "max_tokens" or response.parsed_output is None:
        raise LLMError("模型输出不完整")
    return response.parsed_output
