import unittest

from engine_runtime.model_provider_factory import build_configured_model_adapter
from engine_runtime.tokenhub_model_adapter import TencentTokenHubAdapter
from engine_runtime.yuanbao_agent_adapter import YuanbaoSearchAgentAdapter


class ModelProviderFactoryTests(unittest.TestCase):
    def test_provider_must_be_explicit(self):
        with self.assertRaisesRegex(ValueError, "ENGINE_MODEL_PROVIDER"):
            build_configured_model_adapter(environ={})

    def test_yuanbao_agent_provider_is_selected_without_fallback(self):
        adapter = build_configured_model_adapter(
            environ={
                "ENGINE_MODEL_PROVIDER": "yuanbao_search_agent",
                "YUANBAO_AGENT_API_KEY": "key",
                "YUANBAO_AGENT_ID": "agent",
            },
            audit_path=":memory-test:",
        )
        self.assertIsInstance(adapter, YuanbaoSearchAgentAdapter)

    def test_tokenhub_provider_is_selected_only_when_explicit(self):
        adapter = build_configured_model_adapter(
            environ={
                "ENGINE_MODEL_PROVIDER": "tokenhub",
                "TOKENHUB_API_KEY": "key",
                "TOKENHUB_MODEL": "hy4",
            },
            audit_path=":memory-test:",
        )
        self.assertIsInstance(adapter, TencentTokenHubAdapter)

    def test_unknown_provider_does_not_fallback(self):
        with self.assertRaisesRegex(ValueError, "unsupported"):
            build_configured_model_adapter(
                environ={"ENGINE_MODEL_PROVIDER": "yuanbao_app_backend"}
            )

    def test_missing_yuanbao_agent_credentials_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "YUANBAO_AGENT_API_KEY"):
            build_configured_model_adapter(
                environ={"ENGINE_MODEL_PROVIDER": "yuanbao_search_agent"}
            )


if __name__ == "__main__":
    unittest.main()
