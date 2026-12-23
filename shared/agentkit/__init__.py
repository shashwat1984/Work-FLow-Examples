"""agentkit: the small shared layer under all 18 examples.

It holds only what every example needs (the Claude client, tool execution,
retrieval, tracing). The workflow logic itself always lives in the example.
"""

from agentkit.config import Settings
from agentkit.errors import LLMError, LLMRefusalError, LLMTruncatedError
from agentkit.llm import LLMClient, LLMRequest, LLMResponse, ToolCall, create_client, xml

__all__ = [
    "LLMClient",
    "LLMError",
    "LLMRefusalError",
    "LLMRequest",
    "LLMResponse",
    "LLMTruncatedError",
    "Settings",
    "ToolCall",
    "create_client",
    "xml",
]
