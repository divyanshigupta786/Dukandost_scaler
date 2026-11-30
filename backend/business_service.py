import uuid
from datetime import datetime, date
from typing import Dict, Any, List, Optional
from backend.db import get_connection

class BusinessService:
    def __init__(self, shop_id: str = "shop_kirana_001"):
        self.shop_id = shop_id

    # -------------------------------------------------------------------------
    # 1. CUSTOMER & UDHAAR LEDGER
    # -------------------------------------------------------------------------
    def get_customers(self) -> List[Dict[str, Any]]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM customers 
            WHERE shop_id = ? 
            ORDER BY current_balance DESC, name ASC
        """, (self.shop_id,))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    def get_customer_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        conn = get_connection()
        cursor = conn.cursor()
        # Case-insensitive match or like
        cursor.execute("""
            SELECT * FROM customers 
            WHERE shop_id = ? AND LOWER(name) = LOWER(?)
        """, (self.shop_id, name.strip()))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def get_or_create_customer(self, name: str, phone: Optional[str] = None) -> Dict[str, Any]:
        existing = self.get_customer_by_name(name)
        if existing:
            return existing

        conn = get_connection()
        cursor = conn.cursor()
        cust_id = f"cust_{uuid.uuid4().hex[:8]}"
        now = datetime.now().isoformat()
        cursor.execute("""
            INSERT INTO customers (id, shop_id, name, phone, total_credit_given, total_repaid, current_balance, created_at, updated_at)
            VALUES (?, ?, ?, ?, 0.0, 0.0, 0.0, ?, ?)
        """, (cust_id, self.shop_id, name.strip().capitalize(), phone, now, now))
        conn.commit()
        conn.close()
        return self.get_customer_by_name(name)

    def get_customer_ledger(self, customer_id: str) -> List[Dict[str, Any]]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM customer_ledger 
            WHERE shop_id = ? AND customer_id = ?
            ORDER BY created_at DESC
        """, (self.shop_id, customer_id))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    # -------------------------------------------------------------------------
    # 2. INVENTORY MANAGEMENT
    # -------------------------------------------------------------------------
    def get_products(self) -> List[Dict[str, Any]]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM products 
            WHERE shop_id = ? 
            ORDER BY stock_quantity ASC, name ASC
        """, (self.shop_id,))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    def get_low_stock_products(self) -> List[Dict[str, Any]]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM products 
            WHERE shop_id = ? AND stock_quantity <= min_stock_threshold
            ORDER BY stock_quantity ASC
        """, (self.shop_id,))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    def get_product_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM products 
            WHERE shop_id = ? AND LOWER(name) LIKE LOWER(?)
        """, (self.shop_id, f"%{name.strip()}%"))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def add_or_update_product_stock(self, product_name: str, quantity: float, unit: str = "packet") -> Dict[str, Any]:
        conn = get_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        
        prod = self.get_product_by_name(product_name)
        if prod:
            prod_id = prod["id"]
            new_qty = float(prod["stock_quantity"]) + quantity
            cursor.execute("""
                UPDATE products 
                SET stock_quantity = ?, updated_at = ?
                WHERE id = ?
            """, (new_qty, now, prod_id))
        else:
            prod_id = f"prod_{uuid.uuid4().hex[:8]}"
            new_qty = quantity
            cursor.execute("""
                INSERT INTO products (id, shop_id, name, unit, purchase_price, selling_price, stock_quantity, min_stock_threshold, created_at, updated_at)
                VALUES (?, ?, ?, ?, 10.0, 15.0, ?, 5.0, ?, ?)
            """, (prod_id, self.shop_id, product_name.capitalize(), unit, new_qty, now, now))

        # Movement record
        cursor.execute("""
            INSERT INTO inventory_movements (id, shop_id, product_id, movement_type, quantity, quantity_after, note, created_at)
            VALUES (?, ?, ?, 'restock', ?, ?, ?, ?)
        """, (str(uuid.uuid4()), self.shop_id, prod_id, quantity, new_qty, f"Restocked {quantity} {unit}", now))

        conn.commit()
        conn.close()
        return {"id": prod_id, "name": product_name, "stock_quantity": new_qty, "unit": unit}

    # -------------------------------------------------------------------------
    # 3. TRANSACTIONS AND FINANCIAL CALCULATIONS
    # -------------------------------------------------------------------------
    def get_transactions(self, limit: int = 50) -> List[Dict[str, Any]]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM transactions 
            WHERE shop_id = ? 
            ORDER BY created_at DESC 
            LIMIT ?
        """, (self.shop_id, limit))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    def record_confirmed_transaction(self, tx_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Deterministically records transaction and maintains rigorous mathematical balances.
        """
        conn = get_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        tx_id = str(uuid.uuid4())
        
        t_type = tx_data.get("intent") or tx_data.get("type")
        amount = float(tx_data.get("amount") or 0.0)
        desc = tx_data.get("description") or ""
        cust_name = tx_data.get("customer_name")
        prod_name = tx_data.get("product_name")
        qty = tx_data.get("quantity")
        raw_text = tx_data.get("raw_voice_text") or ""

        # Normalize type
        if t_type in ["record_sale", "sale"]:
            t_type = "sale"
        elif t_type in ["record_expense", "expense"]:
            t_type = "expense"
        elif t_type in ["add_udhaar", "credit_given"]:
            t_type = "credit_given"
        elif t_type in ["repay_udhaar", "credit_repaid"]:
            t_type = "credit_repaid"
        elif t_type in ["add_inventory", "restock"]:
            t_type = "restock"

        cust_id = None
        if cust_name:
            cust = self.get_or_create_customer(cust_name)
            cust_id = cust["id"]
            
            if t_type == "credit_given":
                # Increase credit given and current balance
                new_credit = cust["total_credit_given"] + amount
                new_balance = cust["current_balance"] + amount
                cursor.execute("""
                    UPDATE customers 
                    SET total_credit_given = ?, current_balance = ?, updated_at = ?
                    WHERE id = ?
                """, (new_credit, new_balance, now, cust_id))
                
                # Ledger entry
                cursor.execute("""
                    INSERT INTO customer_ledger (id, shop_id, customer_id, transaction_id, entry_type, amount, balance_after, note, created_at)
                    VALUES (?, ?, ?, ?, 'credit_given', ?, ?, ?, ?)
                """, (str(uuid.uuid4()), self.shop_id, cust_id, tx_id, amount, new_balance, desc, now))

            elif t_type == "credit_repaid":
                # Increase total repaid, decrease balance
                new_repaid = cust["total_repaid"] + amount
                new_balance = max(0.0, cust["current_balance"] - amount)
                cursor.execute("""
                    UPDATE customers 
                    SET total_repaid = ?, current_balance = ?, updated_at = ?
                    WHERE id = ?
                """, (new_repaid, new_balance, now, cust_id))
                
                # Ledger entry
                cursor.execute("""
                    INSERT INTO customer_ledger (id, shop_id, customer_id, transaction_id, entry_type, amount, balance_after, note, created_at)
                    VALUES (?, ?, ?, ?, 'payment_received', ?, ?, ?, ?)
                """, (str(uuid.uuid4()), self.shop_id, cust_id, tx_id, amount, new_balance, desc, now))

        # If inventory restock
        prod_id = None
        if t_type == "restock" and prod_name and qty:
            restock_res = self.add_or_update_product_stock(prod_name, float(qty), tx_data.get("unit", "packet"))
            prod_id = restock_res["id"]

        # Insert main transaction row
        cursor.execute("""
            INSERT INTO transactions (id, shop_id, type, amount, description, customer_id, customer_name, product_id, product_name, quantity, raw_voice_text, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (tx_id, self.shop_id, t_type, amount, desc, cust_id, cust_name, prod_id, prod_name, qty, raw_text, now))

        conn.commit()
        conn.close()
        
        return {
            "id": tx_id,
            "type": t_type,
            "amount": amount,
            "customer_name": cust_name,
            "description": desc,
            "created_at": now
        }

    def update_transaction(self, tx_id: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update the amount and/or description of an existing transaction."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM transactions WHERE id = ? AND shop_id = ?", (tx_id, self.shop_id))
        tx = cursor.fetchone()
        if not tx:
            conn.close()
            return None

        tx_dict = dict(tx)
        new_amount = float(payload.get("amount", tx_dict["amount"]))
        new_desc = payload.get("description", tx_dict["description"])
        now = datetime.now().isoformat()

        # Update the transaction row (no updated_at column in SQLite schema)
        cursor.execute("""
            UPDATE transactions SET amount = ?, description = ?
            WHERE id = ? AND shop_id = ?
        """, (new_amount, new_desc, tx_id, self.shop_id))

        # Recompute customer balance if amount changed and customer is associated
        old_amount = float(tx_dict["amount"])
        diff = new_amount - old_amount
        cust_id = tx_dict.get("customer_id")
        t_type = tx_dict.get("type")

        if cust_id and diff != 0:
            cursor.execute("SELECT * FROM customers WHERE id = ?", (cust_id,))
            cust = cursor.fetchone()
            if cust:
                cust = dict(cust)
                if t_type == "udhaar":
                    new_credit = cust["total_credit_given"] + diff
                    new_balance = cust["current_balance"] + diff
                    cursor.execute("""
                        UPDATE customers SET total_credit_given = ?, current_balance = ?, updated_at = ? WHERE id = ?
                    """, (max(0, new_credit), max(0, new_balance), now, cust_id))
                elif t_type == "repayment":
                    new_repaid = cust["total_repaid"] + diff
                    new_balance = cust["current_balance"] - diff
                    cursor.execute("""
                        UPDATE customers SET total_repaid = ?, current_balance = ?, updated_at = ? WHERE id = ?
                    """, (max(0, new_repaid), max(0, new_balance), now, cust_id))

        conn.commit()
        cursor.execute("SELECT * FROM transactions WHERE id = ?", (tx_id,))
        result = cursor.fetchone()
        conn.close()
        return dict(result) if result else None

    def delete_transaction(self, tx_id: str) -> bool:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM transactions WHERE id = ? AND shop_id = ?", (tx_id, self.shop_id))
        tx = cursor.fetchone()
        if not tx:
            conn.close()
            return False

        tx_dict = dict(tx)
        t_type = tx_dict["type"]
        amt = tx_dict["amount"]
        cust_id = tx_dict["customer_id"]

        # Revert customer balances if applicable
        if cust_id:
            cursor.execute("SELECT * FROM customers WHERE id = ?", (cust_id,))
            cust = cursor.fetchone()
            if cust:
                if t_type == "credit_given":
                    new_credit = max(0.0, cust["total_credit_given"] - amt)
                    new_bal = max(0.0, cust["current_balance"] - amt)
                    cursor.execute("UPDATE customers SET total_credit_given = ?, current_balance = ? WHERE id = ?", (new_credit, new_bal, cust_id))
                elif t_type == "credit_repaid":
                    new_repaid = max(0.0, cust["total_repaid"] - amt)
                    new_bal = cust["current_balance"] + amt
                    cursor.execute("UPDATE customers SET total_repaid = ?, current_balance = ? WHERE id = ?", (new_repaid, new_bal, cust_id))

        cursor.execute("DELETE FROM customer_ledger WHERE transaction_id = ?", (tx_id,))
        cursor.execute("DELETE FROM transactions WHERE id = ?", (tx_id,))
        conn.commit()
        conn.close()
        return True

    # -------------------------------------------------------------------------
    # 4. BUSINESS SUMMARY & DASHBOARD METRICS
    # -------------------------------------------------------------------------
    def get_dashboard_metrics(self) -> Dict[str, Any]:
        conn = get_connection()
        cursor = conn.cursor()
        today_str = date.today().isoformat()

        # Today's Sales
        cursor.execute("""
            SELECT COALESCE(SUM(amount), 0.0) as total_sales
            FROM transactions 
            WHERE shop_id = ? AND type = 'sale' AND created_at >= ?
        """, (self.shop_id, today_str))
        today_sales = cursor.fetchone()["total_sales"]

        # Today's Expenses
        cursor.execute("""
            SELECT COALESCE(SUM(amount), 0.0) as total_expenses
            FROM transactions 
            WHERE shop_id = ? AND type = 'expense' AND created_at >= ?
        """, (self.shop_id, today_str))
        today_expenses = cursor.fetchone()["total_expenses"]

        # Total Outstanding Customer Udhaar
        cursor.execute("""
            SELECT COALESCE(SUM(current_balance), 0.0) as total_udhaar
            FROM customers 
            WHERE shop_id = ?
        """, (self.shop_id,))
        total_udhaar = cursor.fetchone()["total_udhaar"]

        # Total Transactions count
        cursor.execute("""
            SELECT COUNT(*) as count 
            FROM transactions 
            WHERE shop_id = ?
        """, (self.shop_id,))
        total_tx_count = cursor.fetchone()["count"]

        # Low stock items count
        cursor.execute("""
            SELECT COUNT(*) as count 
            FROM products 
            WHERE shop_id = ? AND stock_quantity <= min_stock_threshold
        """, (self.shop_id,))
        low_stock_count = cursor.fetchone()["count"]

        # Recent transactions
        cursor.execute("""
            SELECT * FROM transactions 
            WHERE shop_id = ? 
            ORDER BY created_at DESC 
            LIMIT 5
        """, (self.shop_id,))
        recent_txs = [dict(r) for r in cursor.fetchall()]

        # Low stock products list
        cursor.execute("""
            SELECT * FROM products 
            WHERE shop_id = ? AND stock_quantity <= min_stock_threshold 
            ORDER BY stock_quantity ASC 
            LIMIT 5
        """, (self.shop_id,))
        low_stock_items = [dict(r) for r in cursor.fetchall()]

        conn.close()

        # Estimated Gross Margin / Profit for today
        est_profit = max(0.0, today_sales - today_expenses)

        return {
            "today_sales": today_sales,
            "today_expenses": today_expenses,
            "total_udhaar": total_udhaar,
            "total_transactions": total_tx_count,
            "estimated_profit": est_profit,
            "low_stock_count": low_stock_count,
            "low_stock_items": low_stock_items,
            "recent_activity": recent_txs
        }
