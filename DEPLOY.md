# DukaanDost — Deployment Guide
## Sab jagah se kaise chalayein apni app

---

## 🖥️ Option 1: Local (Already Working)

```bash
# Double-click START_DUKAANDOST.bat
# OR run manually:
cd "E:\Scaler x whisprflow"
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```
Open: **http://localhost:8000**

---

## 🌐 Option 2: Deploy on Railway (Free, Recommended for India)

Railway gives you a public HTTPS URL in ~5 minutes.

### Steps:
1. **Create account**: https://railway.app (free tier available)
2. **Install Railway CLI**:
   ```bash
   npm install -g @railway/cli
   railway login
   ```
3. **Deploy**:
   ```bash
   cd "E:\Scaler x whisprflow"
   railway init
   railway up
   ```
4. **Set environment variables** in Railway Dashboard:
   ```
   GEMINI_API_KEY=your_key_here
   SARVAM_API_KEY=your_key_here
   DEMO_SHOP_ID=shop_kirana_001
   ```
5. Your app will be live at: `https://your-app.railway.app`

### `railway.toml` (create this file):
```toml
[build]
builder = "nixpacks"

[deploy]
startCommand = "python -m uvicorn backend.main:app --host 0.0.0.0 --port $PORT"
healthcheckPath = "/health"
```

---

## ☁️ Option 3: Deploy on Render (Free tier)

1. Push code to GitHub
2. Go to https://render.com → New Web Service
3. Connect your GitHub repo
4. Settings:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python -m uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
5. Add environment variables from `.env.example`

---

## 📱 Option 4: Install as PWA on Android/iOS

Once your app is running (locally or deployed):

1. Open Chrome on Android → go to your app URL
2. Tap **⋮ menu → "Add to Home Screen"**
3. Tap **Install**
4. DukaanDost app icon appears on your home screen!
5. Opens fullscreen like a native app 🎉

> **Note**: PWA install works on HTTPS URLs or localhost only.

---

## 🔑 Adding API Keys (Optional Upgrades)

Edit `E:\Scaler x whisprflow\.env`:

```env
# Gemini AI - for smarter Hindi/Hinglish understanding
# Get free key: https://aistudio.google.com/app/apikey
GEMINI_API_KEY=AIza...

# Sarvam AI - for natural Indian voice TTS/STT
# Get key: https://sarvam.ai
SARVAM_API_KEY=...

# Supabase - for cloud PostgreSQL database
# Create project: https://supabase.com
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_KEY=eyJ...
```

Then restart the server. The app auto-detects and uses whichever keys are available.

---

## 🗄️ Migrate to Supabase PostgreSQL (Production)

1. Create a project at https://supabase.com
2. Run `backend/schema.sql` in Supabase SQL editor
3. Add `SUPABASE_URL` and `SUPABASE_KEY` to `.env`
4. Restart server — it will use Supabase instead of SQLite

---

## 📋 Requirements File

Create `requirements.txt` in project root:

```
fastapi>=0.104.0
uvicorn[standard]>=0.24.0
pydantic>=2.0.0
pydantic-settings>=2.0.0
python-multipart>=0.0.6
httpx>=0.25.0
supabase>=2.0.0
```

Install: `pip install -r requirements.txt`

---

## 🏥 Health Check Endpoint

Add this to verify deployment is healthy:
- **URL**: `http://your-domain/health`  
- **Expected**: `{"status": "ok", "version": "1.0"}`

---

## 📞 Support

- Voice not working? → Use text input box below the mic
- Database full? → Click 🔄 Reset Demo Data
- API errors? → Check `.env` file has correct keys
