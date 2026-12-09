"""The one seam where the model client is chosen (plan §3 rule 3, FR-120). `LLM_PROVIDER=mock` is
the only provider the prototype wires. Production would plug a Microsoft Foundry chat client in
here, configured by `FOUNDRY_PROJECT_ENDPOINT` and `FOUNDRY_DEPLOYMENT` (ADR-0003, ADR-0004):
those settings are documented in `.env.example` and never read."""

from __future__ import annotations

from collections.abc import Mapping

from agent_framework import BaseChatClient

from app.config import Settings
from app.llm.mock_client import MockChatClient, TaskScript


def create_chat_client(settings: Settings, handlers: Mapping[str, TaskScript]) -> BaseChatClient:
    """A chat client for the configured provider. `handlers` are the mock's task scripts; a real
    client would ignore them."""
    provider = settings.llm_provider.strip().lower()
    if provider == "mock":
        return MockChatClient(
            handlers=handlers, first_token_ms=settings.mock_first_token_ms, token_delay_ms=settings.mock_token_delay_ms
        )
    if provider == "foundry":
        raise NotImplementedError(
            "LLM_PROVIDER=foundry is the production path (ADR-0003, ADR-0004) and is not wired in the prototype."
        )
    raise ValueError(f"unknown LLM_PROVIDER {settings.llm_provider!r}; the prototype supports 'mock'")
