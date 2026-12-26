# Permanent 24/7 Hosting Guide for MoodyAI

MoodyAI is packaged with `Dockerfile`, `.dockerignore`, and `render.yaml` so you can host it on a **permanent HTTPS URL** that works on every device even when your laptop is turned off.

> **Important:** Do **not** upload `.env`, `data/`, `notes/`, or `uploads/` to a public repository. Use the clean `moodyai-deploy.zip` bundle or push only the code files (already protected by `.gitignore` and `.dockerignore`).

---

## Option A — Render (Free Web Service, Permanent `https://...onrender.com` URL)

1. Create a free GitHub account/repo at https://github.com/new (name it `moodyai`, keep it **Private**).
2. Upload the clean files from `moodyai-deploy.zip` (unzip it first, then drag those files into GitHub → **Commit changes**).
3. Go to https://render.com → **Sign in with GitHub** → **New + → Blueprint**.
4. Select your `moodyai` repo — Render automatically reads **`render.yaml`**.
5. Enter your **`GEMINI_API_KEY`** (and optionally `OPENROUTER_API_KEY`, `GROQ_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `HIGGSFIELD_API_KEY`) in Render's encrypted environment variables panel.
6. Click **Apply** — in ~2 minutes Render gives you a **permanent HTTPS URL** like `https://moodyai.onrender.com`.

> **Note on Render Free Tier:** Free instances spin down after ~15 minutes idle (first request takes ~30–50s to wake up) and have ephemeral disk storage (so chats/notes reset on redeploy unless you attach a paid persistent disk or deploy to a host with persistent volumes).

---

## Option B — Hugging Face Spaces (Free Docker Space, `https://<user>-moodyai.hf.space`)

1. Sign in at https://huggingface.co → **New Space** → SDK: **Docker** → Visibility: **Private** or **Public**.
2. Upload the files from `moodyai-deploy.zip` into the Space's **Files** tab.
3. In Space **Settings → Variables and secrets**, add:
   - Secret: `GEMINI_API_KEY` (and any other API keys you want)
   - Variable: `PORT` = `7860`
4. Your permanent HTTPS URL goes live automatically!

---

## Option C — Railway (Fast Docker Hosting with Persistent Volume)

1. Sign in at https://railway.app → **New Project → Deploy from GitHub repo** (`moodyai`).
2. Add your `GEMINI_API_KEY` in **Variables**.
3. Mount a **Volume** at `/app/storage` so your SQLite DB, email accounts, chats, notes, and uploads persist permanently across restarts!
4. Generate a domain under **Settings → Networking**.
