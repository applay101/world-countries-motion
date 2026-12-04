# Free LLM tokens (توکن‌های رایگان)

One router over every permanent free LLM tier in [awesome-free-llm-apis](https://github.com/mnfst/awesome-free-llm-apis): Gemini, Groq, Runcrate, NVIDIA, OpenRouter, Cloudflare, Z AI, Gonka, plus Kilo / OVHcloud / LLM7 that need no key at all. When one hits its limit, the next one answers, so the free quotas add up.

- **What is working right now:** [`STATUS.md`](STATUS.md) (checked every day at 04:17 UTC; `status.json` for code).
- **Use it in code:** `from free_llm import chat; chat("prompt", task="write")`. Tasks: `write`, `fast`, `translate`, `vision`, `long`. `want_json=True` returns parsed JSON in `r["json"]`.
- **Use it from a Claude session** (the sandbox cannot reach the providers, GitHub can): push `free_llm/requests/<name>.json`, wait about a minute, `git pull`, read `free_llm/results/<name>.md` / `.json`.

```json
{"task": "write", "system": "You are a YouTube scriptwriter.",
 "jobs": [{"id": "hooks", "prompt": "Write 5 hooks about Japan"},
          {"id": "fa", "task": "translate", "prompt": "Translate to Persian: ..."}]}
```

## Add a key (اضافه کردن کلید)
GitHub → this repo → Settings → Secrets and variables → Actions → **New repository secret**, with exactly these names:

| Secret | Where to get it | Free quota |
|---|---|---|
| `GEMINI_API_KEY` | aistudio.google.com/app/apikey | daily quota per model, no card |
| `GROQ_API_KEY` | console.groq.com/keys | 1,000 req + 200K tokens/day per model |
| `RUNCRATE_API_KEY` | runcrate.ai (sign in with GitHub) | weekly allowance, no card |
| `NVIDIA_API_KEY` | build.nvidia.com | rate-limited, non-commercial trial |
| `OPENROUTER_API_KEY` | openrouter.ai/keys | 50 req/day on `:free` models |
| `CF_API_TOKEN` + `CF_ACCOUNT_ID` | dash.cloudflare.com (Workers AI token) | 10,000 neurons/day |
| `ZAI_API_KEY`, `GONKA_API_KEY` | optional extras | see STATUS.md |

Then Actions → **Free LLM status** → Run workflow, and STATUS.md shows it as ✅.

Privacy: free tiers may keep prompts for training. Use them for public content (scripts, titles, captions, translations), never for clients' personal data.
