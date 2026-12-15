"""Run every business question in sql/analysis/ against the warehouse and print the answers.

Usage:  python -m src.run_analysis
"""
import pandas as pd

from src.config import DB_PATH, SQL_DIR
from src.load import connect


def main() -> None:
    pd.set_option("display.width", 160)
    pd.set_option("display.max_columns", 20)
    conn = connect(DB_PATH)
    try:
        for sql_file in sorted((SQL_DIR / "analysis").glob("*.sql")):
            query = sql_file.read_text(encoding="utf-8")
            question = next((line[3:] for line in query.splitlines() if line.startswith("-- Q")), sql_file.name)
            print("\n" + "=" * 100 + f"\n{question}\n" + "=" * 100)
            result = pd.read_sql(query, conn)
            print(result.to_string(index=False) if not result.empty else "(no rows yet)")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
