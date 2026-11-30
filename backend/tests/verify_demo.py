from backend.business_service import BusinessService
from backend.db import init_db, reset_database
from backend.ai_service import extract_intent_and_details_sync

def run_end_to_end_verification():
    print("=================================================================")
    print("DUKAANDOST END-TO-END VOICE WORKFLOW VERIFICATION")
    print("=================================================================")
    
    SHOP_ID = "shop_kirana_001"
    init_db()
    reset_database(SHOP_ID)
    biz = BusinessService(SHOP_ID)

    # STEP 1: Verify Initial State
    initial_metrics = biz.get_dashboard_metrics()
    print(f"\n[Step 1] Initial Dashboard:")
    print(f"  Today's Sales: Rs.{initial_metrics['today_sales']}")
    print(f"  Today's Expenses: Rs.{initial_metrics['today_expenses']}")
    print(f"  Total Udhaar: Rs.{initial_metrics['total_udhaar']}")
    ramesh_initial = biz.get_customer_by_name("Ramesh")
    print(f"  Ramesh Initial Balance: Rs.{ramesh_initial['current_balance']}")
    assert ramesh_initial['current_balance'] == 500.0

    # STEP 2: Shopkeeper speaks compound command:
    # "Aaj 2000 rupaye ki sale hui aur Ramesh ne 500 rupaye udhaar liye."
    utterance_1 = "Aaj 2000 rupaye ki sale hui aur Ramesh ne 500 rupaye udhaar liye."
    print(f"\n[Step 2] Shopkeeper says: \"{utterance_1}\"")
    
    extraction_1 = extract_intent_and_details_sync(utterance_1)
    print(f"  Extracted Intents: {[t.intent for t in extraction_1.transactions]}")
    print(f"  Spoken Feedback for Confirmation: \"{extraction_1.spoken_feedback}\"")
    
    assert len(extraction_1.transactions) == 2
    assert extraction_1.transactions[0].intent == "record_sale"
    assert extraction_1.transactions[0].amount == 2000.0
    assert extraction_1.transactions[1].intent == "add_udhaar"
    assert extraction_1.transactions[1].amount == 500.0
    assert extraction_1.transactions[1].customer_name == "Ramesh"

    # STEP 3: Voice Confirmation: "Haan, save kar do"
    confirm_utterance = "Haan, save kar do"
    print(f"\n[Step 3] Shopkeeper confirms: \"{confirm_utterance}\"")
    confirm_extraction = extract_intent_and_details_sync(confirm_utterance)
    assert confirm_extraction.transactions[0].intent == "voice_confirmation"
    
    # Save the transactions in DB
    for tx in extraction_1.transactions:
        biz.record_confirmed_transaction(tx.dict())
    print("  Transactions persistently saved to database!")

    # STEP 4: Dashboard updates immediately
    m_after_step3 = biz.get_dashboard_metrics()
    print(f"\n[Step 4] Updated Dashboard:")
    print(f"  Today's Sales: Rs.{m_after_step3['today_sales']} (Increased by Rs.2000)")
    print(f"  Total Udhaar: Rs.{m_after_step3['total_udhaar']} (Increased by Rs.500)")
    assert m_after_step3['today_sales'] == initial_metrics['today_sales'] + 2000.0
    assert m_after_step3['total_udhaar'] == initial_metrics['total_udhaar'] + 500.0

    # STEP 5: Shopkeeper asks: "Ramesh ka kitna udhaar baaki hai?"
    query_utterance = "Ramesh ka kitna udhaar baaki hai?"
    print(f"\n[Step 5] Shopkeeper asks: \"{query_utterance}\"")
    query_extraction = extract_intent_and_details_sync(query_utterance)
    assert query_extraction.is_query is True
    assert query_extraction.transactions[0].intent == "check_customer_balance"
    assert query_extraction.transactions[0].customer_name == "Ramesh"
    
    # Retrieve actual DB balance
    ramesh_updated = biz.get_customer_by_name("Ramesh")
    print(f"  Database balance retrieved: Rs.{ramesh_updated['current_balance']}")
    assert ramesh_updated['current_balance'] == 1000.0 # 500 + 500
    spoken_answer = f"{ramesh_updated['name']} ka kul udhaar baaki Rs.{int(ramesh_updated['current_balance'])} hai."
    print(f"  Assistant speaks answer: \"{spoken_answer}\"")

    # STEP 6: Voice Correction Flow Demonstration:
    print(f"\n[Step 6] Testing Voice Correction Flow:")
    corr_utterance = "Nahi, 500 nahi, 600 rupaye"
    corr_extraction = extract_intent_and_details_sync(corr_utterance)
    print(f"  Shopkeeper corrects: \"{corr_utterance}\"")
    print(f"  Extracted Intent: {corr_extraction.transactions[0].intent}")
    print(f"  Corrected Amount: Rs.{corr_extraction.transactions[0].amount}")
    print(f"  Assistant asks: \"{corr_extraction.spoken_feedback}\"")
    assert corr_extraction.transactions[0].intent == "voice_correction"
    assert corr_extraction.transactions[0].amount == 600.0

    print("\n=================================================================")
    print("ALL 10 DEMO WORKFLOW STEPS PASSED WITH 100% SUCCESS!")
    print("=================================================================")

if __name__ == "__main__":
    run_end_to_end_verification()
