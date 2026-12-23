"""Errors the workflows can catch by meaning instead of by SDK class."""


class LLMError(RuntimeError):
    """The model did not give a usable answer."""


class LLMTruncatedError(LLMError):
    """The answer hit max_tokens. Raise LLM_MAX_TOKENS or ask for less."""


class LLMRefusalError(LLMError):
    """The model declined the request."""
