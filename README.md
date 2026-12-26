# MoodyAI

A private, customizable, local-first AI assistant web app built with **Python 3.12 (FastAPI)** and a zero-dependency **HTML/CSS/JS** interface. Zero subscription fees, zero telemetry, zero external CDNs.

## Highlights

- **Smart Chat + Auto-Failover** — Powered by **Google Gemini (`gemini-3-flash-preview`)** by default with automatic failover across `gemini-3.5-flash-lite` and `gemini-3.5-flash` if a model hits temporary `503`/`429`/timeout. Also supports **OpenRouter (`openrouter/free`)**, **Groq (`llama-3.3-70b-versatile`)**, **OpenAI (`gpt-6.2-sol`)**, **Anthropic (`claude-sonnet-5-6`)**, and **100% local Ollama** (`qwen2.5:1.5b` for chat, `moondream:latest` auto-routed for vision).
- **Accurate Vision & File Reference** — Attach, **drag & drop**, or **paste (`Ctrl+V`)** screenshots, images (`png/jpg/webp/gif`), **PDFs** (text extracted via `pypdf`), Markdown, CSV, JSON, code, and plain text files right into chat or **Media Studio** (reference image for Gemini).
- **Live Conversation Mode (`Talk Mode`)** — Casual voice + text chat powered by the free built-in browser Web Speech API, with an animated mic orb, **Auto-listen** hands-free toggle, **Stop voice**, and a relaxed spoken style.
- **Summarize Chat to a Local File** — Click **Summarize to file** (or just ask MoodyAI in chat) to save a structured Markdown summary directly inside `notes/` with one-click download and editing.
- **Local Notes & File Agent Tools** — Sandboxed inside `notes/` (`create_note`, `read_note`, `update_note`, `search_notes`, `list_notes`, `delete_note`), plus a split-pane Notes editor (`Ctrl+K` to search).
- **Online Web Search & Webpage Reader** — Uses free, key-less public JSON APIs (**DuckDuckGo Instant Answer** & **Wikipedia**) with SSRF protection (blocks private/localhost URLs). Respects **Strict Offline Mode**.
- **Media Studio** —
  - **Images · Gemini** (`gemini-3.1-flash-image`, saved locally to `generated_images/`, optional reference image)
  - **Videos · Higgsfield** (`bytedance/seedance-2.0/text-to-video`, async job polling + automatic `.mp4` download into `generated_videos/`)
- **Customizable Pastel & Accent UI Themes** —
  - **6 pastel background presets** (*Blush Pink*, *Mint Cream*, *Sky Mist*, *Lavender Haze*, *Peach Milk*, *Buttercream*) + **Custom background color picker** with automatic readable contrast
  - **6 accent palettes** (*Ember*, *Ocean*, *Forest*, *Lavender*, *Rose*, *Gold*) + **Custom accent color picker**
  - **4 surface tones** (*Warm*, *Neutral*, *Midnight*, *Botanical*) + **Dark / Light toggle**
- **Free Extras** — **Prompt Library** (`Prompts` tab), **chat search**, **Pin/Unpin** chats, **Export** (`.md` / `.json`), **Copy / Read aloud / Regenerate** message actions, and **5 Mood presets**.

## Privacy & Legality Guarantee

MoodyAI **never** scrapes consumer chat websites or bypasses paid subscriptions. It connects **only** to official documented APIs using your own API keys—or runs **100% offline** via local Ollama. All conversations (`data/moodyai.db`), uploads (`uploads/`), notes (`notes/`), images (`generated_images/`), and videos (`generated_videos/`) stay strictly on your computer.

Toggle **Strict Offline Mode** in **Settings & Privacy** to hard-block every outbound cloud/web request—even when API keys are saved in `.env`.

## Quick Start (Windows)

Double-click **`run.bat`** — it automatically starts local Ollama (if installed) and launches MoodyAI at **http://127.0.0.1:8000**.

Or start manually in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

## Official API Keys (Optional, Saved Locally in `.env`)

- **Google Gemini (free tier for chat/vision + images):** https://aistudio.google.com/apikey
- **OpenRouter (free auto-router `openrouter/free` & 100s of models):** https://openrouter.ai/keys
- **Groq (ultra-fast free tier):** https://console.groq.com/keys
- **OpenAI (pay-as-you-go):** https://platform.openai.com/api-keys
- **Anthropic (pay-as-you-go):** https://console.anthropic.com/
- **Higgsfield AI (video generation):** https://api.higgsfield.ai
