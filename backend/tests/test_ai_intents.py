import pytest
import asyncio
from backend.ai_service import extract_intent_and_details
from backend.models import IntentType

@pytest.mark.asyncio
async def test_compound_sentence_extraction():
    # User scenario from spec:
    # "Aaj 2000 rupaye ki sale hui aur Ramesh ne 500 rupaye udhaar liye."
    text = "Aaj 2000 rupaye ki sale hui aur Ramesh ne 500 rupaye udhaar liye."
    extraction = await extract_intent_and_details(text)
    
    assert len(extraction.transactions) == 2
    
    # 1st: Sale of 2000
    t1 = extraction.transactions[0]
    assert t1.intent == IntentType.RECORD_SALE
    assert t1.amount == 2000.0
    
    # 2nd: Udhaar to Ramesh of 500
    t2 = extraction.transactions[1]
    assert t2.intent == IntentType.ADD_UDHAAR
    assert t2.customer_name.lower() == "ramesh"
    assert t2.amount == 500.0

@pytest.mark.asyncio
async def test_customer_balance_query():
    text = "Ramesh ka kitna udhaar baaki hai?"
    extraction = await extract_intent_and_details(text)
    assert extraction.is_query is True
    assert extraction.transactions[0].intent == IntentType.CHECK_CUSTOMER_BALANCE
    assert extraction.transactions[0].customer_name.lower() == "ramesh"

@pytest.mark.asyncio
async def test_voice_correction_intent():
    text = "Nahi, 500 nahi, 600 rupaye"
    extraction = await extract_intent_and_details(text)
    assert extraction.transactions[0].intent == IntentType.VOICE_CORRECTION
    assert extraction.transactions[0].amount == 600.0

@pytest.mark.asyncio
async def test_inventory_restock_intent():
    text = "10 packet Maggi stock mein add kar do"
    extraction = await extract_intent_and_details(text)
    assert extraction.transactions[0].intent == IntentType.ADD_INVENTORY
    assert extraction.transactions[0].quantity == 10.0
    assert "maggi" in extraction.transactions[0].product_name.lower()
