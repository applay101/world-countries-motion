# وضعیت توکن‌های رایگان (Free LLM status)

آخرین بررسی: **2026-12-04 17:16 UTC**

سرویس‌های فعال الان: **2** از 11

| ترتیب | سرویس | وضعیت | مدلی که جواب داد | سهمیه رایگان |
|---|---|---|---|---|
| 10 | [Google Gemini](https://aistudio.google.com/app/apikey) | 🔑 کلید لازم: `GEMINI_API_KEY` | — | No card. Daily quota per model (see AI Studio). |
| 20 | [Groq](https://console.groq.com/keys) | 🔑 کلید لازم: `GROQ_API_KEY` | — | No card. Per model: 30 RPM, 1,000 req/day, 200K tokens/day. |
| 30 | [Runcrate](https://www.runcrate.ai/dashboard/api-keys) | 🔑 کلید لازم: `RUNCRATE_API_KEY` | — | Sign in with GitHub (account 30+ days old), no card. Weekly allowance, resets Monday. |
| 40 | [NVIDIA NIM](https://build.nvidia.com/explore/discover) | 🔑 کلید لازم: `NVIDIA_API_KEY` | — | Free with NVIDIA Developer Program. Rate-limited per model. |
| 50 | [OpenRouter (:free models)](https://openrouter.ai/keys) | 🔑 کلید لازم: `OPENROUTER_API_KEY` | — | 50 requests/day across all free models (20 RPM). |
| 60 | [Cloudflare Workers AI](https://dash.cloudflare.com/profile/api-tokens) | 🔑 کلید لازم: `CF_API_TOKEN` + `CF_ACCOUNT_ID` | — | No card. 10,000 neurons/day shared by all models. |
| 70 | [Z AI (Zhipu)](https://open.bigmodel.cn/usercenter/apikeys) | 🔑 کلید لازم: `ZAI_API_KEY` | — | No card. 1 request at a time. |
| 75 | [Gonka Broker](https://app.gonkabroker.com/signup) | 🔑 کلید لازم: `GONKA_API_KEY` | — | No card, phone check. About 1M tokens/month. |
| 80 | [Kilo Code (no key)](https://app.kilo.ai/profile) | ✅ فعال (2.1s) | nvidia/nemotron-3-ultra-550b-a55b:free | No signup. 200 requests/hour per IP. |
| 85 | [OVHcloud AI Endpoints (no key)](https://www.ovhcloud.com/en/public-cloud/ai-endpoints/catalog/) | ✅ فعال (2.2s) | Qwen3.5-397B-A17B | No signup. 2 requests/minute per IP per model. |
| 90 | [LLM7.io (no key)](https://token.llm7.io) | ⚠️ کلید هست ولی جواب نداد | — | No signup. Undocumented, can stop any time. |

## خطاها

- **LLM7.io (no key)**: gpt-oss:20b: HTTP 429: {"error":{"message":"Your free token allowance has been reached. Please retry in 3600 seconds. To continue with pay-as-you-go, add funds to your accou

## سرویس‌های جدید در لیست اصلی (هنوز وصل نشده)

- [Aion Labs](https://www.aionlabs.ai/app/api-keys/): Permanent free tier. API access requires verifying a payment card, which is never charged. 15 RPM, 20K tokens/day. Specialized for roleplay and storytelling.
- [Cohere](https://dashboard.cohere.com/api-keys): Free "Trial" API key, no credit card. 1,000 API calls/month. Non-commercial use only.
- [AxForge](https://console.axforge.ai/): Permanent free tier: 3M tokens every 30 days, shared across models, after a card check (nothing charged). Open models hosted in the EU (Stockholm, Sweden). OpenAI SDK-compatible.
- [ModelScope](https://modelscope.cn/my/myaccesstoken): Free API-Inference for registered users. Requires Alibaba Cloud account binding + real-name verification.
- [SiliconFlow](https://cloud.siliconflow.cn/account/ak): Permanently free models, no credit card required. Identity verification required. 100+ models in the catalog, most of them paid.

کلید جدید: Settings → Secrets and variables → Actions → New repository secret (اسم دقیق ستون بالا).
بعد Actions → Free LLM status → Run workflow.
