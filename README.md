# DukaanDost (दुकानदोस्त) 🏪🎙️
> **"Bolo apni dukaan se, sambhalo apna business."**

A multilingual, voice-first AI business assistant engineered for Indian kirana store owners, neighborhood grocers, street vendors, and independent retailers. DukaanDost replaces tedious bookkeeping with natural spoken conversation in **Hindi, Hinglish, and English**.

---

## 🌟 Key Capabilities

1. **🎙️ Voice-First Interaction Model**
   - Prominent microphone button is the center of the experience.
   - Natural spoken input in mixed Hindi & English (e.g., *"Aaj 2000 rupaye ki sale hui aur Ramesh ne 500 rupaye udhaar liye"*).
   - Audio feedback reads back recognized transactions and confirms details verbally before saving.
   - Conversational voice corrections (e.g., *"Nahi, 500 nahi, 600 rupaye"*).

2. **🧠 AI Multi-Intent Extraction (Gemini + Local Engine)**
   - Extracts compound statements into multiple discrete structured transactions.
   - Identifies Sales, Expenses, Udhaar (Credit given), Jama (Repayments), Inventory additions, and Business queries.
   - Seamless fallback ensures 100% operation even during network interruptions or API limits.

3. **⚖️ Deterministic Financial Balances**
   - **Zero LLM Hallucinations:** AI strictly parses human language; balances, calculations, and ledgers are computed deterministically in the database.
   - **Accurate Udhaar Math:** `Balance = Total Credit Given - Total Repayments Received`.
   - Repayments are audited in the customer ledger and never counted as new sales.

4. **📦 Smart Inventory Tracking**
   - Voice-directed stock management (e.g., *"10 packet Maggi stock mein add kar do"*).
   - Real-time low-stock alerts with minimum stock threshold checking.

5. **📊 Supplementary Business Dashboard**
   - Instant metrics: Today's Sales, Today's Expenses, Total Outstanding Udhaar, Estimated Gross Profit.
   - Customer Udhaar Ledger with full audit history.
   - One-click demo data reset.

---

## 🏗️ Architecture & Technology Stack

| Layer | Technology | Role |
| :--- | :--- | :--- |
| **Frontend** | React 19, Next.js (App Router), Tailwind CSS | Responsive UI, Web Speech API audio capture & voice playback |
| **Backend** | Python 3, FastAPI, Pydantic | Secure REST endpoints, deterministic financial services |
| **Database** | PostgreSQL / Supabase & SQLite | Persistent transactions, customer ledgers, and stock movements |
| **AI Extraction** | Google Gemini API + NLP Fallback | Context-aware multilingual multi-intent extraction |
| **Speech (STT/TTS)** | Sarvam AI + Web Speech API Fallback | High-fidelity Indic voice transcription & synthesis |

---

## 🚀 Quick Start Guide

### Prerequisites
- Python 3.10+
- Node.js 18+

### 1. Backend Setup
```bash
# From workspace root
# Install python packages if not already present
pip install fastapi uvicorn pydantic pydantic-settings httpx

# Launch FastAPI backend
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
*The backend automatically creates the SQLite database and seeds demo data (Ramesh, Amit, Priya, Milk, Maggi, Bread).*

### 2. Frontend Setup
```bash
# Navigate to frontend
cd frontend

# Run Next.js web application
npm run dev
```
Open **[http://localhost:3000](http://localhost:3000)** in Chrome or your browser.

---

## 🎙️ 10-Step Required End-to-End Demo Workflow

To test the complete workflow:
1. Open the web application at `http://localhost:3000`.
2. Press the big green microphone button.
3. Speak or tap: **"Aaj 2000 rupaye ki sale hui aur Ramesh ne 500 rupaye udhaar liye."**
4. The AI extracts both operations (Sale of ₹2000 + Ramesh Udhaar of ₹500).
5. The assistant speaks back: *"Maine samjha: ₹2000 ki sale aur Ramesh ka ₹500 udhaar. Kya ise save kar doon?"*
6. Speak or tap: **"Haan, save kar do."**
7. The transactions persist to the database.
8. The dashboard immediately updates sales (+₹2000) and market udhaar (+₹500).
9. Ask: **"Ramesh ka kitna udhaar baaki hai?"**
10. The assistant computes Ramesh's exact balance (₹1000) from the ledger and speaks the answer verbally!

### Voice Correction Demonstration
- When the assistant asks for confirmation on an amount (e.g., ₹500), speak:
  **"Nahi, 500 nahi, 600 rupaye."**
- DukaanDost updates the pending transaction to ₹600 without repeating the full sentence!

---

## 🧪 Automated Tests

Run backend tests for financial calculations and intent extraction:
```bash
# Run business logic tests
python -m pytest backend/tests/test_business.py -v

# Run 10-step end-to-end verification script
python -m backend.tests.verify_demo
```

---

## 🔒 Security & Privacy
- Zero hardcoded secrets; all configuration handled via `.env` (see `.env.example`).
- Full shop data isolation via `shop_id` scoping across all ledger queries.
- Supabase SQL schema ready for PostgreSQL row-level security (`backend/schema.sql`).
