import pyodbc
import random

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

try:
    print(f"Connecting to SQL Server '{SERVER_NAME}'...")
    connection = pyodbc.connect(conn_string)
    cursor = connection.cursor()
    print(f"✅ Success! Connected to '{DATABASE_NAME}'.")

    # --- 1. INSERT Account Products ---
    print("\nInserting Dim_AccountProducts...")
    acc_products = [
        ('Basic Savings', 'Savings', 0.50), ('Premium Checking', 'Checking', 0.10),
        ('Money Market', 'Savings', 1.80), ('IRA Savings', 'Savings', 2.50)
    ]
    cursor.executemany(
        "INSERT INTO Dim_AccountProducts (ProductName, ProductType, InterestRate) VALUES (?, ?, ?)",
        acc_products
    )

    # --- 2. INSERT Loan Products ---
    print("Inserting Dim_LoanProducts...")
    loan_products = [
        ('30-Yr Mortgage', 'Mortgage', 500000.00), ('Personal Loan', 'Personal', 25000.00),
        ('Auto Loan', 'Auto', 75000.00), ('Business Line of Credit', 'Business', 150000.00)
    ]
    cursor.executemany(
        "INSERT INTO Dim_LoanProducts (ProductName, ProductType, MaxAmount) VALUES (?, ?, ?)",
        loan_products
    )

    # Commit immediately so the main generator can read the keys
    connection.commit()
    print("✅ Products inserted and committed successfully.")


except Exception as e:
    print(f"❌ An unexpected error occurred: {e}")
    if 'connection' in locals() and connection:
        connection.rollback()
finally:
    if 'cursor' in locals() and cursor:
        cursor.close()
    if 'connection' in locals() and connection:
        connection.close()
        print("\nSQL Server connection is closed.")