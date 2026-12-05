
from ai.sql_assistant import execute_sql_with_diagnostics


def test_application_transaction_settings():

    query = """
        SELECT COUNT(*) AS total_records
        FROM public."Assignment"
    """

    columns, rows, diagnostics = execute_sql_with_diagnostics(
        query
    )

    print("\nDATAPILOT AI TRANSACTION SECURITY AUDIT")
    print("=" * 55)

    for setting, value in diagnostics.items():
        print(f"{setting}: {value}")

    print("\nQUERY RESULTS")
    print("Columns:", columns)
    print("Rows:", rows)

    # Read-only transaction verification
    assert diagnostics["transaction_read_only"] == "on"

    # Statement timeout verification
    assert int(diagnostics["statement_timeout_ms"]) == 10000

    # Lock timeout verification
    assert int(diagnostics["lock_timeout_ms"]) == 2000

    # Search path verification
    assert diagnostics["search_path"] == "pg_catalog, public"

    # Dataset verification
    assert rows[0][0] == 536641

    print("\nALL TRANSACTION SECURITY CHECKS PASSED")
