from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Query, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from typing import Optional, Dict, Any, List
import os
import logging

from backend.config import settings
from backend.db import init_db, seed_demo_data, reset_database
from backend.models import MultiTransactionExtraction, ConfirmationActionRequest
from backend.ai_service import extract_intent_and_details
from backend.speech_service import speech_to_text_sarvam, text_to_speech_sarvam
from backend.business_service import BusinessService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("dukaandost")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Backend API for DukaanDost - Voice-first Kirana Business Assistant"
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    init_db()
    seed_demo_data(settings.DEMO_SHOP_ID)
    logger.info("Database initialized and demo shop seeded.")

@app.get("/health")
async def health_check():
    return {"status": "ok", "version": settings.VERSION, "project": settings.PROJECT_NAME}

# -----------------------------------------------------------------------------
# 1. VOICE & AI ENDPOINTS
# -----------------------------------------------------------------------------
@app.post("/api/voice/process-text", response_model=MultiTransactionExtraction)
async def process_voice_text(payload: Dict[str, Any] = Body(...)):
    """
    Process recognized speech text from browser SpeechRecognition or Sarvam STT.
    Extracts intents, quantities, amounts, customer names, and prepares spoken responses.
    """
    text = payload.get("text", "").strip()
    shop_id = payload.get("shop_id", settings.DEMO_SHOP_ID)
    context = payload.get("context", {})

    if not text:
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    extraction = await extract_intent_and_details(text, context)
    biz = BusinessService(shop_id)

    # If it is a query intent (like asking for Ramesh's balance or low stock), resolve deterministically!
    if extraction.is_query and extraction.transactions:
        intent = extraction.transactions[0].intent
        
        # Balance query
        if intent == "check_customer_balance":
            cust_name = extraction.transactions[0].customer_name
            if cust_name:
                cust = biz.get_customer_by_name(cust_name)
                if cust:
                    bal = int(cust["current_balance"])
                    extraction.spoken_feedback = f"Bhai sahab, {cust['name']} ji ke paas kul ₹{bal} ka udhaar bacha hua hai."
                    extraction.query_answer = f"{cust['name']}: Total udhaar ₹{bal}"
                else:
                    extraction.spoken_feedback = f"Khaate mein {cust_name} naam ka koi grahak nahi dikh raha hai."
                    extraction.query_answer = f"{cust_name} nahi mila."
            else:
                metrics = biz.get_dashboard_metrics()
                extraction.spoken_feedback = f"Apni dukaan par sabhi grahakon ka milakar kul ₹{int(metrics['total_udhaar'])} ka udhaar baaki hai."
                extraction.query_answer = f"Kul Udhaar: ₹{int(metrics['total_udhaar'])}"

        # Low stock query
        elif intent == "check_low_stock":
            low_items = biz.get_low_stock_products()
            if low_items:
                item_names = [f"{it['name']} ({int(it['stock_quantity'])} {it['unit']})" for it in low_items[:3]]
                extraction.spoken_feedback = f"Suniye, ye samaan jaldi mangwa lijiye, stock khatam hone wala hai: {', '.join(item_names)}."
                extraction.query_answer = f"Kam Stock: {', '.join(item_names)}"
            else:
                extraction.spoken_feedback = "Dukaan par sara stock ekdum badiya hai, koi bhi samaan kam nahi hai!"
                extraction.query_answer = "Sabhi stock theek hain."

        # Daily sales query
        elif intent == "ask_daily_sales":
            metrics = biz.get_dashboard_metrics()
            extraction.spoken_feedback = f"Bhai sahab, aaj subah se ab tak dukaan par kul ₹{int(metrics['today_sales'])} ki bikri ho chuki hai."
            extraction.query_answer = f"Aaj ki sale: ₹{int(metrics['today_sales'])}"

        # Daily expense query
        elif intent == "ask_daily_expenses":
            metrics = biz.get_dashboard_metrics()
            extraction.spoken_feedback = f"Aaj dukaan ka kul kharcha ₹{int(metrics['today_expenses'])} hua hai."
            extraction.query_answer = f"Aaj ka kharcha: ₹{int(metrics['today_expenses'])}"

        # Profit inquiry
        elif intent == "ask_profit":
            metrics = biz.get_dashboard_metrics()
            extraction.spoken_feedback = f"Bikri aur kharche ka hisaab lagayein toh aaj lagbhag ₹{int(metrics['estimated_profit'])} ka munafa banta hai."
            extraction.query_answer = f"Anumanit Munafa: ₹{int(metrics['estimated_profit'])}"

        # Overall business summary
        elif intent == "ask_business_summary":
            m = biz.get_dashboard_metrics()
            extraction.spoken_feedback = f"Aaj ka pura hisaab ye raha: Bikri hui ₹{int(m['today_sales'])}, kharcha gaya ₹{int(m['today_expenses'])}, aur market mein udhaar hai ₹{int(m['total_udhaar'])}."
            extraction.query_answer = f"Sale: ₹{int(m['today_sales'])} | Kharcha: ₹{int(m['today_expenses'])} | Udhaar: ₹{int(m['total_udhaar'])}"

    return extraction

@app.post("/api/voice/process-audio")
async def process_voice_audio(
    file: UploadFile = File(...),
    shop_id: str = Form(settings.DEMO_SHOP_ID),
    language_code: str = Form("hi-IN")
):
    """
    Accepts raw audio recorded by browser, sends to Sarvam STT (if configured),
    and processes the transcript.
    """
    audio_bytes = await file.read()
    transcript = await speech_to_text_sarvam(audio_bytes, language_code)
    if not transcript:
        return {
            "status": "error",
            "message": "Sarvam API not configured or audio unclear. Please use browser speech-to-text fallback.",
            "transcript": None
        }

    extraction = await extract_intent_and_details(transcript)
    return {
        "status": "success",
        "transcript": transcript,
        "extraction": extraction
    }

@app.post("/api/voice/tts")
async def generate_tts(payload: Dict[str, Any] = Body(...)):
    """
    Generates spoken audio for an answer using Sarvam AI or returns status for Web Speech API fallback.
    """
    text = payload.get("text", "")
    lang = payload.get("language_code", "hi-IN")
    audio_b64 = await text_to_speech_sarvam(text, lang)
    if audio_b64:
        return {"status": "success", "audio_base64": audio_b64}
    return {"status": "fallback_web_speech", "text": text}

# -----------------------------------------------------------------------------
# 2. CONFIRMATION & EXECUTION ENDPOINTS
# -----------------------------------------------------------------------------
@app.post("/api/transactions/confirm")
async def confirm_pending_transactions(req: ConfirmationActionRequest):
    """
    Executes and persists verified transactions into Supabase/SQLite after shopkeeper confirms.
    """
    biz = BusinessService(req.shop_id or settings.DEMO_SHOP_ID)
    saved_records = []

    if req.action == "cancel":
        return {
            "status": "cancelled",
            "message": "Transactions discarded.",
            "spoken_feedback": "Theek hai, entry cancel kar di gayi hai."
        }

    for tx in req.pending_transactions:
        saved = biz.record_confirmed_transaction(tx)
        saved_records.append(saved)

    metrics = biz.get_dashboard_metrics()
    return {
        "status": "confirmed",
        "saved_count": len(saved_records),
        "records": saved_records,
        "spoken_feedback": "Sabhi entries safalta-purvak save ho gayi hain!",
        "updated_metrics": metrics
    }

# -----------------------------------------------------------------------------
# 3. BUSINESS ENTITIES & LEDGER ENDPOINTS
# -----------------------------------------------------------------------------
@app.get("/api/dashboard/metrics")
async def get_metrics(shop_id: str = Query(settings.DEMO_SHOP_ID)):
    biz = BusinessService(shop_id)
    return biz.get_dashboard_metrics()

@app.get("/api/customers")
async def list_customers(shop_id: str = Query(settings.DEMO_SHOP_ID)):
    biz = BusinessService(shop_id)
    return biz.get_customers()

@app.get("/api/customers/{customer_id}/ledger")
async def get_customer_ledger(customer_id: str, shop_id: str = Query(settings.DEMO_SHOP_ID)):
    biz = BusinessService(shop_id)
    return biz.get_customer_ledger(customer_id)

@app.post("/api/customers")
async def create_customer(payload: Dict[str, Any] = Body(...)):
    biz = BusinessService(payload.get("shop_id", settings.DEMO_SHOP_ID))
    name = payload.get("name")
    if not name:
        raise HTTPException(status_code=400, detail="Customer name is required")
    return biz.get_or_create_customer(name, payload.get("phone"))

@app.get("/api/inventory")
async def list_inventory(shop_id: str = Query(settings.DEMO_SHOP_ID)):
    biz = BusinessService(shop_id)
    return biz.get_products()

@app.post("/api/inventory/restock")
async def restock_product(payload: Dict[str, Any] = Body(...)):
    biz = BusinessService(payload.get("shop_id", settings.DEMO_SHOP_ID))
    name = payload.get("name")
    qty = float(payload.get("quantity", 0))
    unit = payload.get("unit", "packet")
    return biz.add_or_update_product_stock(name, qty, unit)

@app.get("/api/transactions")
async def list_transactions(shop_id: str = Query(settings.DEMO_SHOP_ID), limit: int = 50):
    biz = BusinessService(shop_id)
    return biz.get_transactions(limit)

@app.delete("/api/transactions/{transaction_id}")
async def delete_transaction(transaction_id: str, shop_id: str = Query(settings.DEMO_SHOP_ID)):
    biz = BusinessService(shop_id)
    success = biz.delete_transaction(transaction_id)
    if not success:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return {"status": "success", "message": "Transaction deleted successfully"}

@app.patch("/api/transactions/{transaction_id}")
async def edit_transaction(transaction_id: str, payload: Dict[str, Any] = Body(...)):
    """Update amount and/or description of an existing transaction."""
    shop_id = payload.get("shop_id", settings.DEMO_SHOP_ID)
    biz = BusinessService(shop_id)
    result = biz.update_transaction(transaction_id, payload)
    if not result:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return {"status": "success", "message": "Transaction updated", "transaction": result}

@app.post("/api/system/reset-demo")
async def reset_demo(shop_id: str = Query(settings.DEMO_SHOP_ID)):
    reset_database(shop_id)
    biz = BusinessService(shop_id)
    return {"status": "success", "message": "Demo database successfully reset", "metrics": biz.get_dashboard_metrics()}

# -----------------------------------------------------------------------------
# 4. FRONTEND STATIC APP HOSTING + PWA ASSETS
# -----------------------------------------------------------------------------
STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend", "dist")

@app.get("/")
async def serve_frontend():
    index_file = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "DukaanDost API is active. Open /docs for API documentation."}

# PWA specific routes - served with correct MIME types
@app.get("/pwa/manifest.json")
async def serve_manifest():
    path = os.path.join(STATIC_DIR, "manifest.json")
    return FileResponse(path, media_type="application/manifest+json") if os.path.exists(path) else {"error": "not found"}

@app.get("/pwa/sw.js")
async def serve_sw():
    path = os.path.join(STATIC_DIR, "sw.js")
    headers = {"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"}
    return FileResponse(path, media_type="application/javascript", headers=headers) if os.path.exists(path) else {"error": "not found"}

@app.get("/pwa/icon-192.png")
async def serve_icon_192():
    path = os.path.join(STATIC_DIR, "icon-192.png")
    return FileResponse(path, media_type="image/png") if os.path.exists(path) else {"error": "not found"}

@app.get("/pwa/icon-512.png")
async def serve_icon_512():
    path = os.path.join(STATIC_DIR, "icon-512.png")
    return FileResponse(path, media_type="image/png") if os.path.exists(path) else {"error": "not found"}

if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

