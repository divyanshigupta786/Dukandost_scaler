import pytest
from backend.business_service import BusinessService
from backend.db import init_db, reset_database

@pytest.fixture(autouse=True)
def setup_test_db():
    init_db()
    reset_database("test_shop_001")

def test_initial_seed_and_balance_logic():
    biz = BusinessService("test_shop_001")
    customers = biz.get_customers()
    assert len(customers) >= 4
    
    # Check Ramesh
    ramesh = biz.get_customer_by_name("Ramesh")
    assert ramesh is not None
    assert ramesh["current_balance"] == 500.0

def test_accurate_udhaar_and_repayment_math():
    biz = BusinessService("test_shop_001")
    
    # Ramesh takes 300 more credit
    biz.record_confirmed_transaction({
        "type": "credit_given",
        "customer_name": "Ramesh",
        "amount": 300.0,
        "description": "Biscuits and soap"
    })
    
    ramesh = biz.get_customer_by_name("Ramesh")
    assert ramesh["current_balance"] == 800.0
    assert ramesh["total_credit_given"] == 1100.0 # 800 initial + 300
    
    # Ramesh repays 200
    biz.record_confirmed_transaction({
        "type": "credit_repaid",
        "customer_name": "Ramesh",
        "amount": 200.0,
        "description": "Cash repayment"
    })
    
    ramesh_after = biz.get_customer_by_name("Ramesh")
    # Balance must be 800 - 200 = 600
    assert ramesh_after["current_balance"] == 600.0
    assert ramesh_after["total_repaid"] == 500.0 # 300 initial + 200

def test_repayment_is_not_counted_as_new_sale():
    biz = BusinessService("test_shop_001")
    m_before = biz.get_dashboard_metrics()
    
    # Customer repays 500
    biz.record_confirmed_transaction({
        "type": "credit_repaid",
        "customer_name": "Ramesh",
        "amount": 500.0,
        "description": "Udhaar chukta"
    })
    
    m_after = biz.get_dashboard_metrics()
    # Sales must not increase from customer debt repayments!
    assert m_after["today_sales"] == m_before["today_sales"]

def test_inventory_restock():
    biz = BusinessService("test_shop_001")
    maggi = biz.get_product_by_name("Maggi")
    assert maggi is not None
    init_qty = maggi["stock_quantity"]
    
    biz.record_confirmed_transaction({
        "type": "restock",
        "product_name": "Maggi",
        "quantity": 10.0,
        "unit": "packet",
        "description": "Maggi delivery"
    })
    
    maggi_updated = biz.get_product_by_name("Maggi")
    assert maggi_updated["stock_quantity"] == init_qty + 10.0
