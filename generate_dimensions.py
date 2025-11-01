import pyodbc
from faker import Faker
import random
import datetime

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

try:
    print(f"Connecting to SQL Server '{SERVER_NAME}'...")
    connection = pyodbc.connect(conn_string)
    cursor = connection.cursor()
    print(f"✅ Success! Connected to '{DATABASE_NAME}'.")

    # -------------------------------------------------------------
    # PHASE A: POPULATE Dim_Branches (MUST BE DONE FIRST)
    # -------------------------------------------------------------

    # Check if branches exist (to prevent duplicates if rerun)
    cursor.execute("SELECT COUNT(*) FROM Dim_Branches")
    if cursor.fetchone()[0] == 0:
        print("\n[PHASE A] Populating Dim_Branches...")
        branches = [
            ('Downtown Central', 'CityA', 'Central', 'M. Rodriguez'),
            ('North Shore Branch', 'CityB', 'North', 'J. Chen'),
            ('West Valley Center', 'CityC', 'West', 'S. Patel'),
            ('Southwood Tower', 'CityD', 'South', 'A. Kim')
        ]
        cursor.executemany("INSERT INTO Dim_Branches (BranchName, City, Region, ManagerName) VALUES (?, ?, ?, ?)", branches)
        connection.commit()
        print("✅ Dim_Branches added and committed.")

    # Fetch Branch Keys for the Banker table
    cursor.execute("SELECT BranchKey FROM Dim_Branches")
    branch_keys = [row[0] for row in cursor.fetchall()]

    # -------------------------------------------------------------
    # PHASE B: POPULATE Dim_Banker
    # -------------------------------------------------------------

    # Check if bankers exist (to prevent duplicates if rerun)
    cursor.execute("SELECT COUNT(*) FROM Dim_Banker")
    if cursor.fetchone()[0] == 0:
        print("\n[PHASE B] Populating Dim_Banker...")
        bankers = []
        for i in range(20): # 20 Relationship Managers
            bankers.append((
                f"RM{100+i}", fake.first_name(), fake.last_name(), random.choice(branch_keys)
            ))
        cursor.executemany("INSERT INTO Dim_Banker (BankerID, FirstName, LastName, BranchKey) VALUES (?, ?, ?, ?)", bankers)
        connection.commit()
        print("✅ Dim_Banker added and committed.")

    # Fetch Banker Keys for Customer table
    cursor.execute("SELECT BankerKey FROM Dim_Banker")
    banker_keys = [row[0] for row in cursor.fetchall()]

    # -------------------------------------------------------------
    # PHASE C: GENERATE AND LINK 5,000 CUSTOMERS
    # -------------------------------------------------------------

    NUM_CUSTOMERS = 5000
    print(f"\n[PHASE C] Generating {NUM_CUSTOMERS} customers...")

    # Tier keys: 1=Bronze, 2=Silver, 3=Gold, 4=Platinum (already committed in SQL script)
    tier_distribution = [1, 1, 1, 1, 1, 2, 2, 3, 4]
    customers_to_insert = []

    for i in range(NUM_CUSTOMERS):
        tier = random.choice(tier_distribution)

        # High-tier customers are more likely to have an RM
        if tier >= 3 and random.random() < 0.9:
            banker_key = random.choice(banker_keys)
        elif random.random() < 0.3:
            banker_key = random.choice(banker_keys)
        else:
            banker_key = None

        customers_to_insert.append((
            f"CUST{100000 + i}", fake.first_name(), fake.last_name(), fake.country(),
            random.choice(['Low', 'Low', 'Medium', 'High']), tier, banker_key,
            fake.date_between(start_date='-5y', end_date='today')
        ))

    cursor.executemany("INSERT INTO Dim_Customers (CustomerID, FirstName, LastName, Country, RiskProfile, TierKey, BankerKey, RegistrationDate) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", customers_to_insert)
    connection.commit()
    print("✅ Dim_Customers added and committed.")

    print("\n-----------------------------------------------------------")
    print("Core Dimensions (Branches, Bankers, Customers) are complete.")
    print("-----------------------------------------------------------")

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