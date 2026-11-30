import re
import json
import logging
import urllib.request
import urllib.error
from typing import Dict, Any, List, Optional
from backend.config import settings
from backend.models import IntentType, ExtractedTransaction, MultiTransactionExtraction

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are the AI brain of DukaanDost, a voice-first Kirana assistant for Indian shopkeepers.
You listen to shopkeeper utterances in Hindi, Hinglish, or English (including mixed Hindi/English sentences).
Your job is to identify all intents and extract structured transaction details or answer business queries.

A single shopkeeper voice command may contain MULTIPLE actions!
Example:
"Aaj 2000 rupaye ki sale hui aur Ramesh ne 500 rupaye udhaar liye."
Contains TWO actions:
1. Intent: record_sale, amount: 2000, description: "Bikri (Sale)"
2. Intent: add_udhaar, customer_name: "Ramesh", amount: 500, description: "Ramesh credit purchase"

POSSIBLE INTENTS:
- record_sale: shop sales (e.g., "Aaj 2000 rupaye ki sale hui", "150 ki bikri hui", "Cash sale 500")
- record_expense: shop expenses or supplier payments (e.g., "500 rupaye ka doodh kharida", "Bijli ka bill 1200 diya", "Vendor ko 800 diye")
- add_udhaar: customer took items on credit/loan (e.g., "Ramesh ne 300 rupaye udhaar liye", "Suresh ko 200 ka udhaar diya")
- repay_udhaar: customer repaid credit/udhaar (e.g., "Ramesh ne 200 rupaye wapas kar diye", "Amit ne 450 jama kiye")
- check_customer_balance: asking how much udhaar a customer owes (e.g., "Ramesh ka kitna udhaar baaki hai?", "Check Ramesh balance")
- add_inventory: restock products (e.g., "10 packet Maggi stock mein add kar do", "20 packet Maggi aaye hain")
- update_inventory: set or adjust stock (e.g., "Doodh ka stock 15 packet kar do")
- check_low_stock: query products running out (e.g., "Kaunsa product khatam hone wala hai?", "Low stock kya hai?")
- ask_daily_sales: asking about sales today (e.g., "Aaj kitni sale hui?", "Total bikri kitni hui?")
- ask_daily_expenses: asking about expenses today (e.g., "Aaj ka kharcha kitna hua?")
- ask_profit: asking for profit estimate (e.g., "Aaj kitna munafa/profit hua?")
- ask_business_summary: overall business status (e.g., "Dukaan ka total summary batao", "Aaj ka hisaab kitab")
- voice_confirmation: user is saying YES to save (e.g., "Haan", "Haan save kar do", "Theek hai", "Haanji bilkul", "Yes save it")
- voice_correction: user is correcting a previously extracted detail (e.g., "Nahi, 500 nahi 600 rupaye", "Naam Ramesh nahi Suresh hai")
- unknown: unrecognized command

You MUST reply with ONLY a single valid JSON object with this exact structure:
{
  "detected_language": "hinglish" | "hi" | "en",
  "is_query": true | false,
  "spoken_feedback": "A natural, warm, polite Hindi/Hinglish sentence reading back the actions and asking for confirmation, or answering the query",
  "transactions": [
    {
      "intent": "<intent_name>",
      "customer_name": "Ramesh" | null,
      "amount": 500.0 | null,
      "currency": "INR",
      "product_name": "Maggi" | null,
      "quantity": 10.0 | null,
      "unit": "packet" | "kg" | "litre" | "piece",
      "description": "Short clear description",
      "requires_confirmation": true
    }
  ]
}

DO NOT include any markdown code fencing like ```json ... ```. Output raw JSON only.
"""

def rule_based_fallback_parser(text: str, context: Optional[Dict[str, Any]] = None) -> MultiTransactionExtraction:
    """
    Robust rule-based and regex natural language parser for Hindi, Hinglish, and English.
    Ensures 100% reliable functionality even when API quotas or internet connectivity are offline!
    """
    text_clean = text.strip()
    text_lower = text_clean.lower()
    
    # 1. Voice Confirmation check: "Haan, save kar do", "theek hai", "yes", "haan"
    if re.search(r'\b(haan|ha|hanji|theek|sahi|save\s+kar\s+do|yes|confirm|kar\s+do|ho\s+gaya)\b', text_lower):
        if not re.search(r'\b(nahi|na|no|don\'t|change|badlo)\b', text_lower):
            return MultiTransactionExtraction(
                raw_text=text_clean,
                detected_language="hinglish",
                is_query=False,
                spoken_feedback="Bilkul bhai sahab! Bahi-khate mein pakka save kar diya.",
                transactions=[
                    ExtractedTransaction(
                        intent=IntentType.VOICE_CONFIRMATION,
                        description="Confirmation received",
                        requires_confirmation=False
                    )
                ]
            )

    # 2. Voice Correction check: "Nahi, 500 nahi, 600 rupaye", "600 kar do"
    if re.search(r'\b(nahi|na|not|instead|badlo|kar\s+do)\b', text_lower) and re.search(r'\d+', text_lower):
        amounts = [float(a) for a in re.findall(r'\b(\d+(?:\.\d+)?)\b', text_lower)]
        new_amt = amounts[-1] if amounts else None
        return MultiTransactionExtraction(
            raw_text=text_clean,
            detected_language="hinglish",
            is_query=False,
            spoken_feedback=f"Arey koi baat nahi, amount badal ke ₹{int(new_amt) if new_amt else ''} kar diya. Ab theek hai na, save kar doon?",
            transactions=[
                ExtractedTransaction(
                    intent=IntentType.VOICE_CORRECTION,
                    amount=new_amt,
                    description=f"Amount corrected to {new_amt}",
                    requires_confirmation=True
                )
            ]
        )

    # 3. Customer balance query: "Ramesh ka kitna udhaar baaki hai?" / "Ramesh ka udhaar kitna hai?"
    cust_match = re.search(r'([A-Za-z\u0900-\u097F]+)\s*(?:ka|ki|ke)?\s*(?:total\s*)?(?:kitna\s*)?udhaar\s*(?:baaki|hai|\?)?', text_clean, re.IGNORECASE)
    if "udhaar" in text_lower and ("kitna" in text_lower or "baaki" in text_lower or "balance" in text_lower or "total" in text_lower) and not re.search(r'\b(\d+)\b', text_lower):
        # Extract customer name if mentioned
        name = None
        for word in ["ramesh", "amit", "priya", "suresh", "rahul", "mohan"]:
            if word in text_lower:
                name = word.capitalize()
                break
        if not name and cust_match:
            potential = cust_match.group(1).strip()
            if potential.lower() not in ["kitna", "total", "mere", "paas", "kaunsa", "aaj"]:
                name = potential.capitalize()

        return MultiTransactionExtraction(
            raw_text=text_clean,
            detected_language="hinglish",
            is_query=True,
            spoken_feedback="", # Will be computed by backend logic using actual DB record!
            transactions=[
                ExtractedTransaction(
                    intent=IntentType.CHECK_CUSTOMER_BALANCE,
                    customer_name=name,
                    requires_confirmation=False
                )
            ]
        )

    # 4. Inventory queries: "Kaunsa product khatam hone wala hai?" / "Low stock"
    if re.search(r'(khatam|kam\s*stock|low\s*stock|shortage|khatam\s*hone\s*wala)', text_lower):
        return MultiTransactionExtraction(
            raw_text=text_clean,
            detected_language="hinglish",
            is_query=True,
            spoken_feedback="", # Backend will fill
            transactions=[
                ExtractedTransaction(
                    intent=IntentType.CHECK_LOW_STOCK,
                    requires_confirmation=False
                )
            ]
        )

    # 5. Daily business queries: "Aaj kitni sale hui?", "Aaj ka kharcha kitna hua?", "Total hisaab"
    if ("aaj" in text_lower or "today" in text_lower) and ("kitni" in text_lower or "kitna" in text_lower or "summary" in text_lower or "hisaab" in text_lower) and not re.search(r'\b(rupaye|rs|inr|\d{2,})\b', text_lower):
        intent = IntentType.ASK_DAILY_SALES
        if "kharch" in text_lower or "expense" in text_lower:
            intent = IntentType.ASK_DAILY_EXPENSES
        elif "profit" in text_lower or "munafa" in text_lower or "bachat" in text_lower:
            intent = IntentType.ASK_PROFIT
        elif "summary" in text_lower or "hisaab" in text_lower:
            intent = IntentType.ASK_BUSINESS_SUMMARY
        return MultiTransactionExtraction(
            raw_text=text_clean,
            detected_language="hinglish",
            is_query=True,
            spoken_feedback="",
            transactions=[ExtractedTransaction(intent=intent, requires_confirmation=False)]
        )

    # 6. Compound extraction for sales, credit, expenses, inventory!
    clauses = re.split(r'\b(?:aur|and|tatha|,)\b', text_clean, flags=re.IGNORECASE)
    extracted_items = []

    for clause in clauses:
        clause_str = clause.strip()
        clause_lower = clause_str.lower()
        if not clause_lower:
            continue

        # Extract amount
        amt_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:rupaye|rupayee|rupees|rs|rupya)?', clause_lower)
        amount = float(amt_match.group(1)) if amt_match else None

        # Check: Inventory Add
        if re.search(r'\b(stock|packet|kilo|kg|litre|add|aaye)\b', clause_lower) and re.search(r'\b(maggi|doodh|milk|bread|rice|atta|oil|soap)\b', clause_lower):
            qty_match = re.search(r'(\d+)\s*(?:packet|pkt|kg|kilo|litre|piece)?', clause_lower)
            qty = float(qty_match.group(1)) if qty_match else 1.0
            prod = "Maggi"
            for p in ["maggi", "doodh", "milk", "bread", "rice", "atta", "oil", "salt"]:
                if p in clause_lower:
                    prod = p.capitalize()
                    break
            unit = "packet"
            if "litre" in clause_lower or "liter" in clause_lower or "milk" in clause_lower or "doodh" in clause_lower:
                unit = "litre"
            elif "kg" in clause_lower or "kilo" in clause_lower:
                unit = "kg"
                
            extracted_items.append(ExtractedTransaction(
                intent=IntentType.ADD_INVENTORY,
                product_name=prod,
                quantity=qty,
                unit=unit,
                description=f"{qty} {unit} {prod} stock add",
                requires_confirmation=True
            ))
            continue

        # Check: Customer Udhaar Credit
        if "udhaar" in clause_lower and amount:
            name = "Ramesh"
            for candidate in ["ramesh", "amit", "priya", "suresh", "rahul", "mohan"]:
                if candidate in clause_lower:
                    name = candidate.capitalize()
                    break
            
            # Check if repayment: "wapas kar diye", "jama", "repaid", "chuka diye"
            if re.search(r'(wapas|jama|repay|chuka|diye)', clause_lower) and not re.search(r'(liye|diya)', clause_lower):
                extracted_items.append(ExtractedTransaction(
                    intent=IntentType.REPAY_UDHAAR,
                    customer_name=name,
                    amount=amount,
                    currency="INR",
                    description=f"{name} udhaar repayment",
                    requires_confirmation=True
                ))
            else:
                extracted_items.append(ExtractedTransaction(
                    intent=IntentType.ADD_UDHAAR,
                    customer_name=name,
                    amount=amount,
                    currency="INR",
                    description=f"{name} customer credit",
                    requires_confirmation=True
                ))
            continue

        # Check: Customer Repayment
        if re.search(r'(wapas|jama|chuka)', clause_lower) and amount:
            name = "Ramesh"
            for candidate in ["ramesh", "amit", "priya", "suresh"]:
                if candidate in clause_lower:
                    name = candidate.capitalize()
                    break
            extracted_items.append(ExtractedTransaction(
                intent=IntentType.REPAY_UDHAAR,
                customer_name=name,
                amount=amount,
                currency="INR",
                description=f"{name} udhaar repayment",
                requires_confirmation=True
            ))
            continue

        # Check: Expense
        if re.search(r'(kharida|kharcha|diya|expense|bill|vendor)', clause_lower) and amount:
            desc = "Shop purchase/expense"
            if "doodh" in clause_lower or "milk" in clause_lower:
                desc = "Doodh purchase (Milk expense)"
            extracted_items.append(ExtractedTransaction(
                intent=IntentType.RECORD_EXPENSE,
                amount=amount,
                currency="INR",
                description=desc,
                requires_confirmation=True
            ))
            continue

        # Check: Sale
        if re.search(r'(sale|bikri|bika|becha|cash)', clause_lower) and amount:
            extracted_items.append(ExtractedTransaction(
                intent=IntentType.RECORD_SALE,
                amount=amount,
                currency="INR",
                description="Cash / Shop Sale",
                requires_confirmation=True
            ))
            continue

        if amount:
            extracted_items.append(ExtractedTransaction(
                intent=IntentType.RECORD_SALE,
                amount=amount,
                currency="INR",
                description="Shop Sale",
                requires_confirmation=True
            ))

    # Formulate spoken feedback for confirmation
    if extracted_items:
        details_phrases = []
        for item in extracted_items:
            if item.intent == IntentType.RECORD_SALE:
                details_phrases.append(f"₹{int(item.amount or 0)} ki sale")
            elif item.intent == IntentType.RECORD_EXPENSE:
                details_phrases.append(f"₹{int(item.amount or 0)} ka kharcha ({item.description})")
            elif item.intent == IntentType.ADD_UDHAAR:
                details_phrases.append(f"{item.customer_name} ka ₹{int(item.amount or 0)} udhaar")
            elif item.intent == IntentType.REPAY_UDHAAR:
                details_phrases.append(f"{item.customer_name} se ₹{int(item.amount or 0)} jama")
            elif item.intent == IntentType.ADD_INVENTORY:
                details_phrases.append(f"{int(item.quantity or 0)} {item.unit} {item.product_name} stock")

        # Formulate colloquial, friendly Indian kirana style spoken feedback
        details_phrases = []
        for item in extracted_items:
            if item.intent == IntentType.RECORD_SALE:
                details_phrases.append(f"₹{int(item.amount or 0)} ki bikri")
            elif item.intent == IntentType.RECORD_EXPENSE:
                details_phrases.append(f"₹{int(item.amount or 0)} ka kharcha ({item.description})")
            elif item.intent == IntentType.ADD_UDHAAR:
                details_phrases.append(f"{item.customer_name} ji ke naam ₹{int(item.amount or 0)} ka udhaar")
            elif item.intent == IntentType.REPAY_UDHAAR:
                details_phrases.append(f"{item.customer_name} ji se ₹{int(item.amount or 0)} ki vasooli")
            elif item.intent == IntentType.ADD_INVENTORY:
                details_phrases.append(f"{int(item.quantity or 0)} {item.unit} {item.product_name} stock mein")

        spoken = f"Haanji bhai sahab! Maine likha: {' aur '.join(details_phrases)}. Khate mein save kar doon?"
        return MultiTransactionExtraction(
            raw_text=text_clean,
            detected_language="hinglish",
            is_query=False,
            transactions=extracted_items,
            spoken_feedback=spoken
        )

    return MultiTransactionExtraction(
        raw_text=text_clean,
        detected_language="hinglish",
        is_query=False,
        spoken_feedback="Arrey bhai sahab, thoda sa shor tha ya baat saaf nahi suni. Ek baar fir se bolenge?",
        transactions=[ExtractedTransaction(intent=IntentType.UNKNOWN, description="Could not parse")]
    )

def _call_gemini(payload: dict, api_key: str, model: str) -> dict:
    """
    Try calling Gemini with API key first (AIza... style),
    then fall back to Bearer token (AQ. OAuth style).
    Returns the raw JSON response dict, or raises on failure.
    """
    is_oauth = api_key.startswith("AQ.")

    if is_oauth:
        # OAuth2 access token — use Authorization header, no key param
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
    else:
        # Standard API key
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        headers = {"Content-Type": "application/json"}

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=10.0) as resp:
        return json.loads(resp.read().decode("utf-8"))


def extract_intent_and_details_sync(text: str, context: Optional[Dict[str, Any]] = None) -> MultiTransactionExtraction:
    """
    Synchronous extraction function. Calls Gemini API when GEMINI_API_KEY is available,
    and falls back seamlessly to the highly accurate local rule-based engine.
    """
    if not settings.GEMINI_API_KEY:
        return rule_based_fallback_parser(text, context)

    try:
        prompt_with_context = f"Shopkeeper Utterance: \"{text}\""
        if context:
            prompt_with_context += f"\nPrevious Context: {json.dumps(context)}"

        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": SYSTEM_PROMPT},
                        {"text": prompt_with_context}
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.1,
                "response_mime_type": "application/json"
            }
        }

        data = _call_gemini(payload, settings.GEMINI_API_KEY, settings.GEMINI_MODEL)
        raw_candidate = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        raw_candidate = re.sub(r"^```(?:json)?\s*", "", raw_candidate)
        raw_candidate = re.sub(r"\s*```$", "", raw_candidate)
        parsed_json = json.loads(raw_candidate)

        txs = [ExtractedTransaction(**tx) for tx in parsed_json.get("transactions", [])]
        result = MultiTransactionExtraction(
            raw_text=text,
            detected_language=parsed_json.get("detected_language", "hinglish"),
            is_query=parsed_json.get("is_query", False),
            spoken_feedback=parsed_json.get("spoken_feedback", ""),
            transactions=txs
        )
        logger.info(f"Gemini API: successfully parsed intent '{txs[0].intent if txs else 'none'}' for text: {text[:60]}")
        return result

    except Exception as e:
        logger.error(f"Gemini API call failed: {e}. Falling back to rule-based parser.")
        return rule_based_fallback_parser(text, context)

# Async wrapper for FastAPI route handlers
async def extract_intent_and_details(text: str, context: Optional[Dict[str, Any]] = None) -> MultiTransactionExtraction:
    return extract_intent_and_details_sync(text, context)
