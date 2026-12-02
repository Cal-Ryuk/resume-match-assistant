# 🚀 Deployment Guide: from code to live app

Everything happens in your web browser. You don't need to install Python or run anything on your computer.

**Total time:** about 15–20 minutes.

---

## Step 1: Get a Gemini API key 🔑

1. Go to **https://aistudio.google.com/apikey** and sign in with your Google account.
2. Click **Create API key**. Pick or create a Google Cloud project if it asks.
3. Copy the key and keep it somewhere private for now.

> ⚠️ **Never** put this key in any file you upload to GitHub. If it leaks, delete it in AI Studio and create a new one.

---

## Step 2: Create a GitHub repository 📁

1. Sign in at **https://github.com** (create a free account if you don't have one).
2. Go to **https://github.com/new**.
3. Fill in:
   - **Repository name:** `resume-match-assistant`
   - **Visibility:** **Public** (good for your portfolio; Private also works with Streamlit)
   - **Leave all "Initialize" boxes unchecked.** The project already has a README and `.gitignore`.
4. Click **Create repository**.

---

## Step 3: Upload the project files ⬆️

### Option A: GitHub website (easiest)

1. On your new empty repo page, click the **"uploading an existing file"** link.
2. Open the `resume-match-assistant` folder on your computer and **select everything inside it**, including the `.streamlit` folder. Drag it all into the GitHub upload box.
   > Drag the folder's **contents**, not the folder itself. `app.py` must end up at the top level of the repo.
3. Scroll down, type a commit message such as `Initial commit`, and click **Commit changes**.
4. **Check the result.** The repo's main page should show:
   ```
   .streamlit/   agents/   core/   docs/   samples/   ui/
   .gitignore    README.md    app.py    requirements.txt
   ```
5. If the `.streamlit` folder is missing (some browsers skip hidden folders):
   **Add file → Create new file**, type `.streamlit/config.toml` as the name, paste in the contents of your local `.streamlit/config.toml`, and click **Commit changes**.
   This file only sets the theme and upload limit, so the app works without it.

### Option B: Git command line (if you have Git installed)

```bash
cd resume-match-assistant
git init
git add .
git commit -m "Initial commit: multi-agent resume assistant"
git branch -M main
git remote add origin https://github.com/<your-username>/resume-match-assistant.git
git push -u origin main
```

---

## Step 4: Deploy on Streamlit Community Cloud ☁️

1. Go to **https://share.streamlit.io** and click **Continue with GitHub**. Allow Streamlit to access your repositories.
2. Click **Create app** (top right), then choose **Deploy a public app from GitHub** (or "from repo").
3. Fill in:
   | Field | Value |
   |-------|-------|
   | Repository | `<your-username>/resume-match-assistant` |
   | Branch | `main` |
   | Main file path | `app.py` |
   | App URL | pick a name, e.g. `my-resume-match` |
4. Click **Advanced settings**:
   - **Python version:** `3.12` (3.11 or newer works)
   - **Secrets:** paste the following, using your real key:
     ```toml
     GEMINI_API_KEY = "paste-your-real-key-here"
     GEMINI_MODEL = "gemini-3.5-flash-lite"
     GEMINI_FALLBACK_MODELS = ["gemini-3.1-flash-lite"]
     ```
     The last line is optional. It lists models to use if the main one is busy.
   - Click **Save**.
5. Click **Deploy**. Streamlit installs the packages from `requirements.txt`, which takes about 2–5 minutes the first time. You can watch the progress in the log panel.

---

## Step 5: Test your live app ✅

1. When the app opens, the sidebar should show **"Gemini API key loaded from secrets"**.
2. Click **✨ Try with sample data**, then **🚀 Analyze & Generate**.
3. After about 20–60 seconds you should see 4 tabs: **Match Report**, **Optimized Resume**, **Cover Letter** and **Agent Outputs**.
4. Try it with your own resume (PDF, DOCX or pasted text) and a real job post.
5. Test the **Download** buttons.

🎉 Your app is live at `https://<your-app-name>.streamlit.app`.

---

## Step 6: Update and maintain 🔄

| I want to... | How |
|--------------|-----|
| Change code | Edit the file on GitHub (pencil icon) and commit. The app **redeploys automatically** in about a minute |
| Change the API key or model | share.streamlit.io → your app → **⋮** → **Settings** → **Secrets** → edit → Save |
| See errors / logs | Open your app → **Manage app** (bottom-right) → logs panel |
| Restart the app | **Manage app** → **⋮** → **Reboot app** |
| Wake a sleeping app | Free apps sleep after a few days with no visits. Click **"Yes, get this app back up"** |

---

## 🛠️ Troubleshooting

| Problem | Cause | Fix |
|---------|-------|-----|
| `ModuleNotFoundError: No module named 'google'` | `requirements.txt` missing or not at the repo root | Make sure `requirements.txt` is next to `app.py` at the top level of the repo |
| `ModuleNotFoundError: No module named 'agents'` (or `core`/`ui`) | Folders uploaded inside an extra parent folder | Make sure `app.py`, `agents/`, `core/` and `ui/` are all at the repo root, and that each folder has its `__init__.py` |
| "No API key found in Streamlit secrets" | Secrets not saved, or wrong name | Secrets must say exactly `GEMINI_API_KEY = "..."`, with the quotes. Save and reboot the app |
| "Gemini rejected the API key" | Wrong or deleted key | Create a new key in AI Studio and update Secrets |
| "Model not found" | Model name typo, or the model isn't available to your key | Check `GEMINI_MODEL` in Secrets. Try another model listed in AI Studio |
| "Rate limit / quota reached" (429) | Free tier requests-per-minute limit hit | Wait 1–2 minutes and try again, or check your quota in AI Studio |
| "Gemini is overloaded right now" (503) | Google's servers for that model are busy. This is temporary and not a bug in your app | Wait a few minutes and retry. The app already retries and falls back to `GEMINI_FALLBACK_MODELS` automatically. You can also set `GEMINI_MODEL` to a less busy model |
| "No text found in this PDF" | The PDF is a scanned image | Upload a DOCX or paste the resume text |
| App stuck on "Your app is in the oven" | First install is still running | Wait 5 minutes. If it fails, read the log for the error line |

---

## ✅ Final checklist

- [ ] Gemini API key created and kept private
- [ ] GitHub repo created with `app.py` at the root
- [ ] `.streamlit/secrets.toml` is **not** in the repo (only `secrets.toml.example`)
- [ ] Streamlit app deployed with Secrets set
- [ ] Sample data run works
- [ ] App link added to the top of your README and to your LinkedIn or portfolio
