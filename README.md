DataPilot — AI-Powered Data Analytics Assistant

An intelligent data analytics application that combines AI, natural language processing, SQL querying, and interactive visualizations to simplify business data analysis.

Overview

DataPilot is an AI-powered analytics platform designed to help users explore datasets, ask questions in natural language, generate SQL-based insights, and visualize business performance through an interactive dashboard.

The application integrates AI capabilities with PostgreSQL and Streamlit to make data analysis more accessible.

Key Features
AI-powered SQL assistance: Convert natural language questions into SQL queries.
Data analytics: Explore datasets and generate meaningful business insights.
Interactive dashboard: Visualize data using Streamlit.
Database integration: Connect to PostgreSQL using SQLAlchemy.
SQL security: Apply query validation, execution controls, and database permission restrictions.
Transaction management: Support safer database transaction handling and cleanup.
Connection recovery: Handle stale database connections.
Data processing: Clean and transform datasets for analysis.
Visualizations: Generate charts for revenue, sales trends, customers, and products.
Technology Stack
Technology	Purpose
Python	Core development
Streamlit	Interactive web application
PostgreSQL	Relational database
SQLAlchemy	Database connectivity
Pandas	Data processing
Gemini API	AI integration
Matplotlib / Plotly	Data visualization
Pytest	Automated testing
Git and GitHub	Version control
Project Structure
text
AI_project/
├── ai/                  # AI and SQL assistant
├── api/                 # API components
├── app/                 # Streamlit application
├── data/
│   ├── raw/             # Original datasets
│   └── processed/       # Cleaned datasets
├── database/            # Database operations
├── ingestion/           # Data ingestion
├── quality/             # Data quality checks
├── rag/                 # Retrieval-augmented generation
├── tests/               # Automated tests
├── transformations/     # Data transformation
├── visualization/       # Charts and dashboards
├── mcp_client/          # MCP client components
├── mcp_server/          # MCP server components
├── requirements.txt
└── README.md

Installation
1. Clone the repository
bash
git clone https://github.com/sohams4/AI_project.git
cd AI_project

2. Create a virtual environment
bash
python -m venv venv


Activate it on Windows Git Bash:

bash
source venv/Scripts/activate

3. Install dependencies
bash
pip install -r requirements.txt

4. Configure environment variables

Create a .env file in the project root.

Configure the required variables:

env
GEMINI_API_KEY=your_gemini_api_key
DB_HOST=localhost
DB_PORT=5433
DB_NAME=datapilot_db
DB_USER=datapilot
DB_PASSWORD=your_database_password


Replace the example values with your actual credentials.

Never commit your .env file or expose API keys and database passwords.

5. Configure PostgreSQL

Ensure PostgreSQL is installed and running, and configure the database and permissions required by the application.

6. Run the application

The main Streamlit entry point should be verified before running.

For example:

bash
streamlit run app/streamlit_app.py

Running Tests

Run the automated test suite:

bash
pytest -v


Run tests with a coverage report:

bash
pip install pytest-cov
pytest --cov=ai --cov=database --cov-report=term-missing

Security

The project includes security-focused functionality such as:

SQL query validation.
Database permission checks.
Read-only access controls where configured.
Transaction cleanup.
Query execution limits.
Database connection recovery.
Environment-based credential management.

Security controls should be validated against the actual deployment configuration.

Future Improvements
Cloud deployment.
Enhanced AI-generated business insights.
More interactive visualizations.
Improved automated test coverage.
User authentication and role management.
Expanded documentation and usage examples.
Author

Soham Shendre

GitHub: https://github.com/sohams4

License

A license has not yet been selected. All rights reserved unless a license is added to this repository.