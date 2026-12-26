"""Explicit target-model provider selection; never silently fall back between products."""
from __future__ import annotations

import os
from typing import Any, Callable

from engine_runtime.hypothesis_generation import invoke_physical_hypothesis_model


def build_configured_model_adapter(
    *,
    provider: str | None = None,
    environ: dict[str, str] | None = None,
    audit_path: str | None = None,
) -> Callable[[dict[str, Any]], str]:
    env = os.environ if environ is None else environ
    selected = provider if provider is not None else env.get("ENGINE_MODEL_PROVIDER", "")
    if selected == "yuanbao_search_agent":
        from engine_runtime.yuanbao_agent_adapter import YuanbaoSearchAgentAdapter
        return YuanbaoSearchAgentAdapter(
            api_key=env.get("YUANBAO_AGENT_API_KEY", ""),
            agent_id=env.get("YUANBAO_AGENT_ID", ""),
            thinking=env.get("YUANBAO_AGENT_THINKING", "enabled"),
            search_mode=env.get("YUANBAO_AGENT_SEARCH_MODE") or None,
            audit_path=audit_path or env.get("ENGINE_MODEL_AUDIT_PATH"),
        )
    if selected == "tokenhub":
        from engine_runtime.tokenhub_model_adapter import TencentTokenHubAdapter
        return TencentTokenHubAdapter(
            api_key=env.get("TOKENHUB_API_KEY", ""),
            model=env.get("TOKENHUB_MODEL", ""),
            base_url=env.get("TOKENHUB_BASE_URL") or None,
            audit_path=audit_path or env.get("ENGINE_MODEL_AUDIT_PATH"),
        )
    if not selected:
        raise ValueError("ENGINE_MODEL_PROVIDER must explicitly be yuanbao_search_agent or tokenhub")
    raise ValueError("unsupported ENGINE_MODEL_PROVIDER; no automatic provider fallback is allowed")


def invoke_configured_physical_hypothesis_model(
    packet: dict[str, Any],
    *,
    provider: str | None = None,
    environ: dict[str, str] | None = None,
    audit_path: str | None = None,
) -> dict[str, Any]:
    adapter = build_configured_model_adapter(
        provider=provider, environ=environ, audit_path=audit_path
    )
    return invoke_physical_hypothesis_model(packet, adapter)
