
cat > README.md <<'EOF'
# DataPilot AI
### AI-Powered Retail Business Intelligence Platform

DataPilot AI is an intelligent retail business analytics platform that combines artificial intelligence, natural language SQL generation, PostgreSQL and interactive visualizations to help businesses understand sales performance.

Users can explore retail data, analyze customers and products, monitor revenue trends, and ask business questions using natural language.

## Key Features

- **AI Analytics Assistant:** Ask business questions using natural language, powered by Google's Gemini API.
- **Natural Language to SQL:** Generate PostgreSQL queries from business questions.
- **Interactive Dashboard:** Monitor business performance using Streamlit and Plotly.
- **Revenue Analytics:** Analyze valid sales revenue and net recorded revenue separately.
- **Product Analytics:** Identify top-performing products.
- **Customer Analytics:** Explore customer purchasing performance.
- **Country Analytics:** Compare revenue across countries.
- **Sales Trends:** Examine daily and monthly revenue trends.
- **Business Insights:** Generate analytical insights and recommendations.
- **Chat History:** Persist and retrieve conversations using PostgreSQL.
- **Data Export:** Export analytical results to CSV and professionally formatted Excel workbooks.

## Revenue Definitions

DataPilot AI maintains two distinct revenue definitions.

### 1. Valid Sales Revenue

Calculated using:

```sql
SUM("Quantity" * "UnitPrice")
```

Required filters:

```sql
WHERE "cancelled_invoice" = FALSE
  AND "invalid_price" = FALSE
  AND "Quantity" > 0
```

Independently verified result:

**£10,642,110.80**

### 2. Net Recorded Revenue

Calculated using:

```sql
SUM("Quantity" * "UnitPrice")
```

Includes all database records without excluding cancelled invoices, invalid prices or negative quantities.

Independently verified result:

**£9,726,006.95**

These metrics represent different business definitions and must never be treated as interchangeable.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application development |
| Streamlit | Interactive dashboard |
| PostgreSQL | Relational database |
| SQLAlchemy | Database connectivity |
| Pandas | Data processing |
| Plotly | Interactive visualizations |
| Google Gemini API | AI-powered analytics |
| SQLGlot | SQL parsing and validation |
| OpenPyXL | Excel report generation |
| Requests | API communication |
| Python-dotenv | Environment configuration |
| Pytest | Automated testing |

## Project Structure

```text
AI_project/
├── ai/
│   ├── data_analyst.py
│   ├── llm_client.py
│   ├── question_processor.py
│   ├── sql_assistant.py
│   └── sql_semantic_validator.py
├── app/
│   └── streamlit_app.py
├── data/
│   ├── raw/
│   └── processed/
├── database/
│   ├── chat_history.py
│   ├── create_table.py
│   ├── db_connection.py
│   ├── inspect_dataset.py
│   └── load_data.py
├── ingestion/
├── quality/
├── tests/
├── transformations/
├── visualization/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/sohams4/AI_project.git
cd AI_project
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/Scripts/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a template.

Required configuration:

```env
DB_HOST=localhost
DB_PORT=5433
DB_NAME=datapilot_db
DB_USER=datapilot_app
DB_PASSWORD=your_database_password

GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
```

Replace placeholder values with your actual credentials.

**Never commit `.env` or expose database passwords and Gemini API keys.**

### 5. Configure PostgreSQL

Ensure PostgreSQL is installed and running.

Create and configure the application database, required tables, and appropriate database permissions.

The application expects the retail dataset in:

```text
public."Assignment"
```

The chat history functionality also requires the configured `public."ChatHistory"` table.

Use the project's database initialization and data-loading scripts where appropriate.

### 6. Launch DataPilot AI

From the project root:

```bash
streamlit run app/streamlit_app.py
```

Open:

http://localhost:8501

## Running Tests

Run the automated tests:

```bash
pytest -v
```

Compile the main application modules:

```bash
python -m py_compile app/streamlit_app.py ai/sql_assistant.py ai/sql_semantic_validator.py ai/llm_client.py ai/question_processor.py database/db_connection.py database/chat_history.py
```

## SQL Security

DataPilot AI incorporates multiple SQL security controls:

- PostgreSQL SQL parsing and validation.
- SELECT-only query enforcement.
- Single-statement restrictions.
- Physical table reference validation.
- Restricted table access.
- Forbidden SQL function and expression checks.
- Read-only database transactions.
- Statement and lock timeouts.
- Restricted PostgreSQL search path.
- Maximum query result limit of 10,000 rows.
- Database execution error handling.

Security controls must remain enabled in production.

## Reports and Exports

The application supports:

- Country revenue CSV exports.
- Excel business reports.
- Executive summaries.
- Country revenue analysis.
- Product performance.
- Customer revenue.
- Daily revenue trends.
- Monthly revenue trends.

Excel reports include six worksheets with formatting and financial number formats.

## Deployment Preparation

Before production deployment:

1. Configure production PostgreSQL credentials.
2. Configure Gemini API credentials using secure environment variables or deployment secrets.
3. Review database permissions and network access.
4. Verify the required Python dependencies.
5. Test chat persistence and error handling.
6. Configure Streamlit deployment settings.
7. Never expose secrets in source code or Git.

The current application is developed and tested in a local Windows environment. Production deployment requires environment-specific configuration and validation.

## Author

**Soham Shendre**

GitHub: https://github.com/sohams4

## License

A license has not yet been selected. All rights reserved unless a license is added to this repository.
EOF
