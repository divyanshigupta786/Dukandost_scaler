from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum

class IntentType(str, Enum):
    RECORD_SALE = "record_sale"
    RECORD_EXPENSE = "record_expense"
    ADD_UDHAAR = "add_udhaar"                   # Customer credit given
    REPAY_UDHAAR = "repay_udhaar"               # Customer repayment received
    CHECK_CUSTOMER_BALANCE = "check_customer_balance"
    ADD_INVENTORY = "add_inventory"
    UPDATE_INVENTORY = "update_inventory"
    CHECK_LOW_STOCK = "check_low_stock"
    ASK_DAILY_SALES = "ask_daily_sales"
    ASK_DAILY_EXPENSES = "ask_daily_expenses"
    ASK_PROFIT = "ask_profit"
    ASK_BUSINESS_SUMMARY = "ask_business_summary"
    VOICE_CONFIRMATION = "voice_confirmation"   # e.g., "Haan, save kar do"
    VOICE_CORRECTION = "voice_correction"       # e.g., "Nahi, 500 nahi 600 rupaye"
    UNKNOWN = "unknown"

class ExtractedTransaction(BaseModel):
    intent: IntentType
    customer_name: Optional[str] = None
    amount: Optional[float] = None
    currency: str = "INR"
    product_name: Optional[str] = None
    quantity: Optional[float] = None
    unit: Optional[str] = "packet"
    description: Optional[str] = None
    requires_confirmation: bool = True
    confidence: float = 1.0

class MultiTransactionExtraction(BaseModel):
    raw_text: str
    detected_language: str = "hinglish" # 'hi', 'en', 'hinglish'
    transactions: List[ExtractedTransaction] = []
    spoken_feedback: str # Human-like spoken confirmation question or answer
    is_query: bool = False # True if it's an inquiry (like checking balance/stock/sales)
    query_answer: Optional[str] = None

class ConfirmationActionRequest(BaseModel):
    action: str # "confirm" or "cancel" or "correct"
    pending_transactions: List[Dict[str, Any]]
    correction_text: Optional[str] = None
    shop_id: Optional[str] = "shop_kirana_001"
