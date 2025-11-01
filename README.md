# 🏦 AI Banking Analyst (Text-to-SQL Enterprise Solution)

### Project Overview

This project demonstrates the creation and deployment of a Generative AI application capable of analyzing a complex, professional-grade **Tier 1 Banking Data Warehouse**. The AI acts as an **Intelligent Analyst**, translating complex business questions asked in natural language (English) directly into executable MS-SQL queries, running them against the database, and then synthesizing the results into clear, decisive business insights.

The entire solution is built on a custom **Star Schema** with over 115,000 synthetic records across 12 tables, simulating a real-world banking environment.

### Core Features

* **Generative Text-to-SQL:** Uses Google's Gemini API to convert complex English questions into optimized SQL queries.
* **Enterprise Data Model:** Built on a Tier 1 star schema including dimensions for **Customers**, **Branches**, **Loan Products**, **Credit Cards**, and facts for **Transactions**, **Account Holdings**, and **Loan Holdings**.
* **Actionable Insights:** Translates raw query results into business context for executive decision-making.
* **Seamless Database Integration:** Uses Python (`pyodbc` and `pandas`) to connect directly to an MS-SQL Server environment.

---

### 💾 Data Model (EnterpriseBankingDB)

The project utilizes a multi-fact star schema for analytical complexity.

| Type | Table Name | Key Attributes | Data Size |
| :--- | :--- | :--- | :--- |
| **Fact** | `Fact_Transactions` | DateKey, AccountKey | ~100,000 |
| **Fact** | `Fact_CreditCardActivity` | DateKey, CardKey | ~15,000 |
| **Dim** | `Dim_Customers` | CustomerKey, TierKey, BankerKey | ~5,000 |
| **Dim** | `Dim_Banker` | BankerKey, BranchKey | ~20 |
| **Dim** | `Dim_LoanProducts` | LoanProductKey | Loan portfolio (facilities) |

---

### 🛠️ How to Set Up and Run the Project

#### Prerequisites

1.  **Python 3.8+**
2.  **MS SQL Server** (LocalDB or a full instance).
3.  **ODBC Driver 17 for SQL Server** installed.
4.  A **Google AI Studio API Key**.

#### Step 1: Database Creation and Seeding

1.  **Create Database:** In SSMS, create a new, blank database named **`EnterpriseBankingDB`**.
2.  **Create Schema:** Run the contents of **`setup/create_db.sql`** in SSMS to build the 12 tables and populate `Dim_Date` and `Dim_Tiers`.
3.  **Generate Data:** Run the following command to populate the database with over 115,000 records.
    ```bash
    python setup/generate_data.py
    ```

#### Step 2: Configure the AI

1.  **Install Libraries:** Install the Python dependencies.
    ```bash
    pip install -r requirements.txt
    ```
2.  **Set API Key:** Set your Gemini API Key as an environment variable (safer and professional).
    ```bash
    setx GOOGLE_API_KEY "YOUR_KEY_HERE"
    ```
    *(You must close and reopen your terminal after running `setx`.)*
3.  **Generate Schema Map:** Create the file the AI uses to understand the database structure.
    ```bash
    python read_schema.py
    ```

#### Step 3: Launch the AI Analyst

Run the main application script in your terminal:

```bash
python app.py