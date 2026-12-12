"""离线 mock 组件：假模型 + 假工具。

接口形态与真实 LLM 一致，这样用 mock 写好的 Agent 代码，接上真模型几乎不用改。
"""

from .llm import MockLLM
from .tools import ToolRegistry, build_registry

__all__ = ["MockLLM", "ToolRegistry", "build_registry"]

