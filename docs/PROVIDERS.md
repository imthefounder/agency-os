# Providers

Detection order is fixed and automatic. The first key present in the environment
(or in `.env`) wins, unless you set `AGENCY_PROVIDER`.

| Provider | Env var | Style |
|---|---|---|
| Anthropic | `ANTHROPIC_API_KEY` | messages |
| OpenAI | `OPENAI_API_KEY` | chat completions |
| DeepSeek | `DEEPSEEK_API_KEY` | chat completions |
| OpenRouter | `OPENROUTER_API_KEY` | chat completions |
| NVIDIA NIM | `NVIDIA_API_KEY` | chat completions |
| Groq | `GROQ_API_KEY` | chat completions |
| Cerebras | `CEREBRAS_API_KEY` | chat completions |
| Together | `TOGETHER_API_KEY` | chat completions |
| Fireworks | `FIREWORKS_API_KEY` | chat completions |
| Perplexity | `PERPLEXITY_API_KEY` | chat completions |
| Mistral | `MISTRAL_API_KEY` | chat completions |
| xAI | `XAI_API_KEY` | chat completions |
| Moonshot (Kimi) | `MOONSHOT_API_KEY` | chat completions |
| Google Gemini | `GOOGLE_API_KEY` or `GEMINI_API_KEY` | chat completions |
| Ollama | none | local, fully offline |

```bash
cp .env.example .env
python3 agency.py config     # shows provider, model, budgets, and key present?
python3 agency.py doctor     # end-to-end check
```

Secrets are never printed. `config` reports `key_present: true/false` and the
key's length, never the value.

## Choosing a model

Set `AGENCY_MODEL` (or the `model` key in `agency.json`). The scheduler is tiered:
agent files carry `model_tier: deep | standard | fast`, which the orchestrator
uses to pick the configured model for deep work and a cheaper one for light work
when the provider exposes both.

## Local-only operation

```bash
ollama pull llama3.1
echo "AGENCY_PROVIDER=ollama" >> .env
echo "AGENCY_MODEL=llama3.1" >> .env
python3 agency.py run "Draft the weekly note."
```

Nothing leaves the machine. Good for confidential founder material.

## Adding a provider

One line in `PROVIDER_PRESETS` in `kernel/config.py`:

```python
"myendpoint": ("https://api.example.com/v1", "MYENDPOINT_API_KEY", "openai"),
```

Anything OpenAI-compatible works without further changes.

## Failure behaviour

Retries with exponential backoff, then a clean run failure: the transcript
records the error, `meta.json` says `failed`, and the deliverable explains what
happened. The workplace never pretends a call succeeded.
