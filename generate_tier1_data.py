import pyodbc
from faker import Faker
import random
import datetime
from decimal import Decimal # Import Decimal to handle the fix

# --- 1. SET YOUR DATABASE DETAILS ---
SERVER_NAME = "ROYSHP"
DATABASE_NAME = "EnterpriseBankingDB"

# --- 2. CONNECTION SETUP ---
conn_string = (
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={SERVER_NAME};"
    f"DATABASE={DATABASE_NAME};"
    f"Trusted_Connection=yes;"
    f"autocommit=False"
)

connection = None
cursor = None
fake = Faker()
START_DATE = datetime.date(2023, 1, 1)

try:
    print(f"Connecting to SQL Server '{SERVER_NAME}'...")
    connection = pyodbc.connect(conn_string)
    cursor = connection.cursor()
    print(f"✅ Success! Connected to '{DATABASE_NAME}'.")

    # -------------------------------------------------------------
    # PHASE A & B: FETCHING EXISTING DIMENSION DATA (5000 CUSTOMERS)
    # -------------------------------------------------------------

    print("\n[PHASE A & B] Fetching existing data for linking...")

    # Fetch all necessary dimension keys
    cursor.execute("SELECT BranchKey FROM Dim_Branches")
    branch_keys = [row[0] for row in cursor.fetchall()]
    cursor.execute("SELECT BankerKey FROM Dim_Banker")
    banker_keys = [row[0] for row in cursor.fetchall()]
    cursor.execute("SELECT ProductKey FROM Dim_AccountProducts")
    acc_product_keys = [row[0] for row in cursor.fetchall()]
    cursor.execute("SELECT LoanProductKey, MaxAmount FROM Dim_LoanProducts")
    loan_product_details = cursor.fetchall()
    cursor.execute("SELECT DateKey, FullDate FROM Dim_Date ORDER BY DateKey")
    date_key_date_pairs = cursor.fetchall()

    # Fetch all generated Customer and Account keys
    cursor.execute("SELECT CustomerKey, TierKey FROM Dim_Customers")
    customer_tier_pairs = cursor.fetchall()
    cursor.execute("SELECT AccountKey, CustomerKey FROM Dim_Accounts")
    account_customer_pairs = cursor.fetchall()
    cursor.execute("SELECT CardKey, CustomerKey FROM Dim_CreditCards")
    card_customer_pairs = cursor.fetchall()


    # --- Check if essential tables are empty and re-insert if necessary ---
    # This prevents the script from failing if the last run rolled back inserts

    # Check Customers
    if not customer_tier_pairs:
        # Re-run customer insert logic here if the table is empty (omitting for brevity, relying on user to re-run the previous script if needed)
        raise Exception("Customer data is missing. Please re-run the script that inserts customers (Phase B).")

    # Check AccountProducts (needed for creating Fact_LoanHoldings)
    if not acc_product_keys:
        raise Exception("Product data is missing. Please re-run the product insert logic.")

    print(f"✅ Loaded {len(customer_tier_pairs)} customers and {len(account_customer_pairs)} accounts.")

    # -------------------------------------------------------------
    # PHASE C: GENERATE FACT DATA (100,000 TRANSACTIONS)
    # -------------------------------------------------------------

    NUM_TRANSACTIONS = 100000
    ttype_names = ['Deposit', 'Withdrawal', 'Transfer', 'POS', 'ATM', 'Salary']

    # Initialize Balances (Use float for calculation consistency now)
    balances = {acc_key: float(random.uniform(500, 15000)) for acc_key, _ in account_customer_pairs}

    transactions_to_insert = []
    loan_holdings_to_insert = []
    card_activity_to_insert = []

    print(f"\n[PHASE C] Generating {NUM_TRANSACTIONS} events and holdings...")

    # 5. Fact_Transactions & Fact_CreditCardActivity (Event Generation)
    for i in range(NUM_TRANSACTIONS):
        date_key, full_date = random.choice(date_key_date_pairs)
        acc_key, cust_key = random.choice(account_customer_pairs)

        # 5a. Bank Transactions
        ttype_name = random.choice(ttype_names)
        is_debit = 0 if ttype_name in ['Deposit', 'Salary'] else 1

        amount = random.uniform(3000, 10000) if ttype_name == 'Salary' else random.uniform(5, 750)

        if is_debit:
            balances[acc_key] -= amount
            if balances[acc_key] < 0: balances[acc_key] = 0
            amount_db = -round(amount, 2) # Store as negative for debits
        else:
            balances[acc_key] += amount
            amount_db = round(amount, 2) # Store as positive

        transactions_to_insert.append((date_key, acc_key, ttype_name, amount_db, fake.city()))

        # 5b. Card Activity (15% of total transactions)
        if random.random() < 0.15 and card_customer_pairs:
            card_key, _ = random.choice(card_customer_pairs)
            card_activity_to_insert.append((
                date_key, card_key, round(random.uniform(15, 500), 2), fake.word(ext_word_list=['Groceries', 'Dining', 'Online Retail', 'Travel'])
            ))


    # 6. Fact_LoanHoldings (Generating 500 random loans)
    print("Generating Loan Facilities (Fact_LoanHoldings)...")

    loan_eligible_customers = [cust_key for cust_key, tier in customer_tier_pairs if tier >= 2]

    for _ in range(500):
        cust_key = random.choice(loan_eligible_customers)
        loan_prod_key, max_amount_decimal = random.choice(loan_product_details)

        # FIX: Convert Decimal to float for multiplication, then convert back
        max_amount = float(max_amount_decimal) # Max_Amount from DB is a Decimal
        original_amount = round(random.uniform(5000, max_amount), 2)

        # This was the error: CurrentBalance was original_amount * 0.9.
        current_balance = round(original_amount * 0.9, 2)

        maturity_date = fake.date_between(start_date='+2y', end_date='+10y')
        date_key, _ = random.choice(date_key_date_pairs)

        loan_holdings_to_insert.append((
            date_key, cust_key, loan_prod_key, current_balance, original_amount, maturity_date
        ))

    # 7. Fact_AccountHoldings (Final Snapshot)
    holdings_to_insert = []
    cursor.execute("SELECT MAX(DateKey) FROM Dim_Date")
    final_date_key = cursor.fetchone()[0]

    for acc_key, balance_float in balances.items():
        holdings_to_insert.append((final_date_key, acc_key, round(balance_float, 2)))


    # --- Bulk Insert ALL Facts ---
    print("Inserting 100,000+ records into Fact tables...")
    cursor.executemany("INSERT INTO Fact_Transactions (DateKey, AccountKey, TransactionType, Amount, Location) VALUES (?, ?, ?, ?, ?)", transactions_to_insert)
    cursor.executemany("INSERT INTO Fact_CreditCardActivity (DateKey, CardKey, TransactionAmount, MerchantCategory) VALUES (?, ?, ?, ?)", card_activity_to_insert)
    cursor.executemany("INSERT INTO Fact_AccountHoldings (DateKey, AccountKey, Balance) VALUES (?, ?, ?)", holdings_to_insert)
    cursor.executemany("INSERT INTO Fact_LoanHoldings (DateKey, CustomerKey, LoanProductKey, CurrentBalance, OriginalAmount, MaturityDate) VALUES (?, ?, ?, ?, ?, ?)", loan_holdings_to_insert)

    print(f"✅ Fact_Transactions inserted ({len(transactions_to_insert)} records).")
    print(f"✅ Fact_CreditCardActivity inserted ({len(card_activity_to_insert)} records).")
    print(f"✅ Fact_AccountHoldings (Final Snapshot) inserted.")
    print(f"✅ Fact_LoanHoldings inserted ({len(loan_holdings_to_insert)} loans).")


    # --- FINAL STEP: COMMIT ALL CHANGES ---
    print("\nCommitting all changes to the database...")
    connection.commit()
    print("✅✅✅ Enterprise Database populated with over 100,000 records successfully! The data is now ready for AI analysis.")

except Exception as e:
    print(f"❌ An unexpected error occurred: {e}")
    print("Rolling back changes...")
    if 'connection' in locals() and connection:
        connection.rollback()
finally:
    if 'cursor' in locals() and cursor:
        cursor.close()
    if 'connection' in locals() and connection:
        connection.close()
        print("\nSQL Server connection is closed.")