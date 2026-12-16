
from database.db import (
    initialize_database,
    get_connection
)

initialize_database()

with get_connection() as connection:

    columns = connection.execute(
        "PRAGMA table_info(sources)"
    ).fetchall()

    print("\nSOURCE TABLE MIGRATION TEST")
    print("---------------------------")

    for column in columns:
        print(column["name"])

    print("\nCHECKING NEW COLUMNS")
    print("--------------------")

    column_names = {
        column["name"]
        for column in columns
    }

    required = [
        "source_type",
        "quality_label",
        "quality_explanation"
    ]

    for name in required:
        print(
            f"{'PASS' if name in column_names else 'FAIL'} | {name}"
        )

print("\nMIGRATION TEST COMPLETED!")
