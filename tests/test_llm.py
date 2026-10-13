"""The model client: provider detection, response parsing, offline behaviour."""
from __future__ import annotations

import json
import os
import unittest
from unittest import mock

from tests.support import AgencyTestCase, make_root
from kernel.config import Config, PROVIDER_PRESETS
from kernel.llm import LLM, OfflineModel, _extract_json


class TestProviderDetection(AgencyTestCase):
    def test_offline_when_nothing_is_configured(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            config = Config(make_root())
            provider, _base, _key, _style, model = config.detect_provider()
            self.assertEqual(provider, "offline")
            self.assertEqual(model, "agency-demo")

    def test_explicit_offline_wins(self):
        config = Config(self.root, data={"offline": True})
        self.assertEqual(config.detect_provider()[0], "offline")

    def test_first_present_key_wins(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "k"}, clear=True):
            provider, base, key, style, _model = Config(make_root()).detect_provider()
            self.assertEqual(provider, "anthropic")
            self.assertEqual(style, "anthropic")
            self.assertTrue(base.startswith("https://"))
            self.assertEqual(key, "k")

    def test_openai_style_preset_is_used(self):
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "k"}, clear=True):
            provider, base, _key, style, model = Config(make_root()).detect_provider()
            self.assertEqual(provider, "groq")
            self.assertEqual(style, "openai")
            self.assertIn("groq", base)
            self.assertTrue(model)

    def test_explicit_provider_beats_ambient_keys(self):
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "a",
                                         "DEEPSEEK_API_KEY": "b"}, clear=True):
            config = Config(make_root(), data={"provider": "deepseek"})
            self.assertEqual(config.detect_provider()[0], "deepseek")

    def test_env_file_is_read(self):
        (self.root / ".env").write_text("OPENROUTER_API_KEY=from-file\n",
                                        encoding="utf-8")
        with mock.patch.dict(os.environ, {}, clear=True):
            provider, _b, key, _s, _m = Config(self.root).detect_provider()
            self.assertEqual(provider, "openrouter")
            self.assertEqual(key, "from-file")

    def test_every_preset_is_well_formed(self):
        for name, (base, key_env, style) in PROVIDER_PRESETS.items():
            with self.subTest(provider=name):
                self.assertIn(style, ("openai", "anthropic"))
                if name not in ("custom", "ollama"):
                    self.assertTrue(base and base.startswith("http"))

    def test_describe_never_leaks_the_key(self):
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "sk-secret"}, clear=True):
            desc = Config(make_root()).describe()
            self.assertNotIn("sk-secret", json.dumps(desc))
            self.assertIs(desc["key_present"], True)


class TestResponseParsing(unittest.TestCase):
    def test_openai_shape(self):
        data = {"choices": [{"message": {"content": "hello"}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5}}
        text, usage = LLM._read_response(data)
        self.assertEqual(text, "hello")
        self.assertEqual(usage["prompt_tokens"], 10)

    def test_anthropic_shape(self):
        data = {"content": [{"type": "text", "text": "hi "},
                            {"type": "text", "text": "there"}],
                "usage": {"input_tokens": 3, "output_tokens": 2}}
        text, usage = LLM._read_response(data)
        self.assertEqual(text, "hi there")
        self.assertEqual(usage["prompt_tokens"], 3)

    def test_anthropic_payload_moves_system_out(self):
        messages = [{"role": "system", "content": "sys"},
                    {"role": "user", "content": "u"}]
        payload = LLM._anthropic_payload(messages, "m", 0.2, 100)
        self.assertEqual(payload["system"], "sys")
        self.assertEqual(len(payload["messages"]), 1)

    def test_list_content_is_flattened(self):
        data = {"choices": [{"message": {"content": [{"text": "a"}, {"text": "b"}]}}]}
        self.assertEqual(LLM._read_response(data)[0], "ab")


class TestJsonExtraction(unittest.TestCase):
    def test_plain_json(self):
        self.assertEqual(_extract_json('{"a": 1}')["a"], 1)

    def test_fenced_json(self):
        self.assertEqual(_extract_json('```json\n{"a": 2}\n```')["a"], 2)

    def test_json_with_chatter_around_it(self):
        self.assertEqual(_extract_json('sure! {"a": 3} hope that helps')["a"], 3)

    def test_list(self):
        self.assertEqual(_extract_json("noise [1, 2] noise"), [1, 2])

    def test_garbage_returns_none(self):
        self.assertIsNone(_extract_json("no json at all"))
        self.assertIsNone(_extract_json(""))


class TestOfflineModel(AgencyTestCase):
    def test_offline_llm_is_labelled_and_shapeful(self):
        llm = LLM(self.agency.config)
        self.assertTrue(llm.offline)
        messages = [{"role": "system", "content": "AGENT: memo-writer (investment memos)"},
                    {"role": "user", "content": "Draft the IC memo for company X"}]
        text = llm.complete(messages)
        self.assertIn("OFFLINE DEMO", text)
        self.assertIn("HEADLINE", text)

    def test_offline_llm_emits_json_when_asked(self):
        llm = LLM(self.agency.config)
        text = llm.complete([{"role": "system", "content": "Reply with JSON subtasks"},
                             {"role": "user", "content": "make a plan with subtasks"}])
        payload = json.loads(text)
        self.assertIn("subtasks", payload)

    def test_offline_review_returns_a_verdict(self):
        llm = LLM(self.agency.config)
        text = llm.complete([{"role": "system", "content": "critic"},
                             {"role": "user", "content": "score this and give verdict"}])
        payload = json.loads(text)
        self.assertIn(payload["verdict"], ("pass", "revise"))

    def test_offline_stats_are_zero_cost(self):
        llm = LLM(self.agency.config)
        llm.complete([{"role": "user", "content": "hi"}])
        stats = llm.stats()
        self.assertTrue(stats["offline"])
        self.assertEqual(stats["total_tokens"], 0)

    def test_http_errors_are_wrapped(self):
        llm = LLM(self.agency.config)
        llm.offline = False
        llm.provider = "openai"
        llm.base_url = "http://127.0.0.1:9/v1"
        llm.style = "openai"
        llm.api_key = "x"
        from kernel.llm import LLMError
        with self.assertRaises(LLMError):
            llm.complete([{"role": "user", "content": "hi"}], retries=0, timeout=2)

    def test_offline_model_never_claims_world_facts(self):
        model = OfflineModel()
        text = model.complete([{"role": "system", "content": "AGENT: researcher (research)"},
                               {"role": "user", "content": "what is the fund's IRR"}])
        self.assertIn("OFFLINE", text)
        self.assertNotIn("IRR is", text)


if __name__ == "__main__":
    unittest.main()
