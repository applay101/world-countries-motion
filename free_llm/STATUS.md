# وضعیت توکن‌های رایگان (Free LLM status)

آخرین بررسی: **2026-12-31 12:26 UTC**

سرویس‌های فعال الان: **4** از 11

| ترتیب | سرویس | وضعیت | مدلی که جواب داد | سهمیه رایگان |
|---|---|---|---|---|
| 10 | [Google Gemini](https://aistudio.google.com/app/apikey) | ✅ فعال (3.3s) | gemini-3.5-flash-lite | No card. Daily quota per model (see AI Studio). |
| 20 | [Groq](https://console.groq.com/keys) | ✅ فعال (0.5s) | openai/gpt-oss-120b | No card. Per model: 30 RPM, 1,000 req/day, 200K tokens/day. |
| 30 | [Runcrate](https://www.runcrate.ai/dashboard/api-keys) | 🔑 کلید لازم: `RUNCRATE_API_KEY` | — | Sign in with GitHub (account 30+ days old), no card. Weekly allowance, resets Monday. |
| 40 | [NVIDIA NIM](https://build.nvidia.com/explore/discover) | 🔑 کلید لازم: `NVIDIA_API_KEY` | — | Free with NVIDIA Developer Program. Rate-limited per model. |
| 50 | [OpenRouter (:free models)](https://openrouter.ai/keys) | 🔑 کلید لازم: `OPENROUTER_API_KEY` | — | 50 requests/day across all free models (20 RPM). |
| 60 | [Cloudflare Workers AI](https://dash.cloudflare.com/profile/api-tokens) | ✅ فعال (1.3s) | @cf/openai/gpt-oss-120b | No card. 10,000 neurons/day shared by all models. |
| 70 | [Z AI (Zhipu)](https://open.bigmodel.cn/usercenter/apikeys) | 🔑 کلید لازم: `ZAI_API_KEY` | — | No card. 1 request at a time. |
| 75 | [Gonka Broker](https://app.gonkabroker.com/signup) | 🔑 کلید لازم: `GONKA_API_KEY` | — | No card, phone check. About 1M tokens/month. |
| 80 | [Kilo Code (no key)](https://app.kilo.ai/profile) | ✅ فعال (0.8s) | kilo-auto/free | No signup. 200 requests/hour per IP. |
| 85 | [OVHcloud AI Endpoints (no key)](https://www.ovhcloud.com/en/public-cloud/ai-endpoints/catalog/) | ⚠️ کلید هست ولی جواب نداد | — | No signup. 2 requests/minute per IP per model. |
| 90 | [LLM7.io (no key)](https://token.llm7.io) | ⚠️ کلید هست ولی جواب نداد | — | No signup. Undocumented, can stop any time. |

## خطاها

- **OVHcloud AI Endpoints (no key)**: Qwen3.5-397B-A17B: HTTP 429: {
  "message":"API rate limit exceeded",
  "request_id":"4e763c3684028576f0eab652f5def278"
}; gpt-oss-120b: HTTP 429: {
  "message":"API rate limit exceeded",
  "request_id":"1090b744e38fa569cfb4015b51fc1d07"
}; Qwen2.5-VL-72B-Instruct: HTTP 429: {
  "message":"API rate 
- **LLM7.io (no key)**: gpt-oss:20b: HTTP 429: {"error":{"message":"Your free token allowance has been reached. Please retry in 3600 seconds. To continue with pay-as-you-go, add funds to your accou

## سرویس‌های جدید در لیست اصلی (هنوز وصل نشده)

- [CLōD](https://app.clod.io): Permanent free tier, no credit card: 50 requests and 200K tokens per day, shared across the free text models. Open models hosted on CLōD's own infrastructure. OpenAI SDK-compatible.
- [FLOPMesh](https://flopmesh.com/broker): Free tier served across calibrated GPUs on the FLOP decentralized network. No credit card, phone, or email required — mint a key directly via `POST https://api.flopmesh.com/v1/free/keys` (up to 3 keys
- [deRouter](https://derouter.app/app/#/keys): Free messages with no key, no account and no card: 10 a day and 6 a minute per IP address, on the default model only, with answers up to 1,024 tokens. All visitors without a key share one daily budget
- [dl.new](https://dl.new/keys): Permanent free tier, no credit card: 10M DeepSeek V4.1 Flash tokens/week (95.5% caching applied) with a GitHub sign-in (account-age check, one free account per person). Flat-rate router for coding age
- [InferDex](https://inferdex.dev/signup): Permanent free models with no credit card required (email verification only). 100M tokens/day and 1 concurrent request on free models (3 concurrent after $5 deposit). OpenAI, Anthropic, and Gemini com
- [Inpherio](https://inpherio.co.uk/register): Permanent free tier, no credit card: an account with a verified email and two-factor sign-in (2FA) can call the models marked Free*, up to 25 free calls a day across them. A UK marketplace where indep
- [Vaaya](https://vaaya.ai/free-llm-api/key): Permanent free tier, no credit card. 200,000 tokens/day and 30 RPM per account on open-weight models, plus 1,000,000 embedding tokens/day. Sign-up needs a GitHub account at least 90 days old.

## عکس و ویدیو رایگان

| نوع | سرویس | آماده؟ | کلید |
|---|---|---|---|
| عکس | Cloudflare FLUX.1 schnell (~150 عکس در روز) | ✅ | `CF_API_TOKEN + CF_ACCOUNT_ID` |
| عکس | Zhipu CogView-3-Flash | 🔑 | `ZAI_API_KEY` |
| عکس | Pollinations (بدون کلید: ۷۶۸ پیکسل، لوگوی کوچک) | ✅ | `POLLINATIONS_API_KEY (اختیاری)` |
| ویدیو | Zhipu CogVideoX-Flash | 🔑 | `ZAI_API_KEY` |
| ویدیو | Pollinations Seedance (با pollen رایگان) | 🔑 | `POLLINATIONS_API_KEY` |

کلید جدید: Settings → Secrets and variables → Actions → New repository secret (اسم دقیق ستون بالا).
بعد Actions → Free LLM status → Run workflow.
