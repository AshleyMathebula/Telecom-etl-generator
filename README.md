# 🚀 Telecom ETL Generator (PostgreSQL + Excel Migration)

## 📌 Overview

This project is a telecom ETL (Extract, Transform, Load) tool designed to migrate legacy Excel-based service configuration data into a PostgreSQL database (Neon), and generate gateway-ready scripts from the database.

Originally built as an Excel parser, the system was extended into a database-driven pipeline to support a one-time telecom gateway migration.

---

## 🧠 Architecture

```
Excel (legacy configuration)
        ↓
Migration Script (batch ETL)
        ↓
Neon PostgreSQL (clean + constrained data)
        ↓
DBHandler (query layer)
        ↓
Script Generator (CLI)
        ↓
Output files (gateway scripts)
```

---

## ✨ Features

* Excel → PostgreSQL batch migration
* Database-driven script generation
* Per-sheet (source-based) script output
* Duplicate-safe migration using constraints
* Data cleaning and normalization
* Interactive CLI
* Logging to file and console
* Secure credentials via `.env`

---

## ⚙️ Installation

```bash
git clone https://github.com/YOUR_USERNAME/telecom-etl-generator.git
cd telecom-etl-generator

python -m venv venv
venv\Scripts\activate

pip install -r requirements.txt
```

---

## 🔐 Environment Setup

Create a `.env` file:

```
DATABASE_URL=your_neon_connection_string
```

---

## 📦 Dependencies

* pandas
* openpyxl
* psycopg2-binary
* python-dotenv

---

## 🔄 Migration (Excel → Database)

Run:

```bash
python migration.py
```

This will:

* Read all Excel sheets
* Normalize column names
* Clean and validate data
* Insert into PostgreSQL
* Prevent duplicates using constraints

---

## 🧪 Usage (Script Generation)

Run:

```bash
python main.py
```

Workflow:

1. Select source sheets (original Excel sheets)
2. Enter Service_ID(s)
3. Assign usernames
4. Preview record counts
5. Generate scripts

---

## 🧾 Output Example

```
output/
├── MO_Connection1_99_script.txt
├── MO_Connection2_99_script.txt
```

Example line:

```
{ "?.?.27840001402" } : Actions SET_DEST_LA("cellc"),SET_ESME_GROUP(SAG_GROUP_1, A_ADDR)
```

---

## 🗂️ Project Structure

```
Telecom_ETL_Generator/
│
├── utils/
│   ├── db_handler.py
│   ├── excel_handler.py
│   ├── file_writer.py
│   ├── logger.py
│   ├── service_summary.py
│   └── premium_rated_codes_generator.py
│
├── migration.py
├── main.py
├── requirements.txt
├── .env (not committed)
└── README.md
```

---

## 🧩 ETL Logic

**Extract**

* Read Excel sheets
* Identify Service_ID and Sub-Identifier columns

**Transform**

* Clean values (remove ?, spaces, hyphens)
* Normalize service IDs
* Deduplicate entries

**Load**

* Insert into PostgreSQL
* Enforce uniqueness constraints

---

## 📊 Migration Summary (Example)

* Rows scanned: 23,044
* Rows migrated: 23,043
* Rows skipped: 1
* Services: 596

---

## 🧾 Logging

Logs are written to:

```
logs/activity.log
```

Includes:

* Database connections
* Migration progress
* Script generation
* Errors and exceptions

---

## 📌 Notes

* Designed for one-time telecom gateway migration
* Safe to rerun (idempotent)
* No API layer required

---

## 📜 License

MIT License
Developed by Ashley Mathebula
