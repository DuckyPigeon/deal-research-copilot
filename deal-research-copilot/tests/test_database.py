
from database.db import (
    initialize_database,
    add_company,
    get_all_companies,
    get_company
)


def main():
    print("Initializing database...")

    initialize_database()

    print("Adding test company...")

    company = add_company(
        company_name="Microsoft",
        website="https://www.microsoft.com",
        domain="microsoft.com",
        industry="Software"
    )

    print("\nSaved company:")
    print(company)

    print("\nTesting duplicate detection...")

    duplicate = add_company(
        company_name=" MICROSOFT ",
        website="https://www.microsoft.com"
    )

    assert duplicate["id"] == company["id"]

    print("Duplicate detection passed!")

    print("\nRetrieving company by ID...")

    retrieved = get_company(company["id"])

    assert retrieved is not None
    assert retrieved["company_name"] == "Microsoft"

    print("Company retrieval passed!")

    print("\nAll saved companies:")

    for item in get_all_companies():
        print(item["id"], item["company_name"], item["industry"])

    print("\nDATABASE TEST PASSED!")


if __name__ == "__main__":
    main()




#test
from database.db import (
    get_research_actions,
    update_research_action_status,
    get_research_action_summary
)

company_id = 1

actions = get_research_actions(company_id)

print("TOTAL ACTIONS:", len(actions))

for action in actions:
    print(
        action["id"],
        action["field_name"],
        action["priority"],
        action["status"]
    )

print("\nSUMMARY:")
print(get_research_action_summary(company_id))


from database.db import (
    get_research_actions,
    update_research_action_status,
    get_research_action_summary
)

company_id = 1

actions = get_research_actions(company_id)

# Select the first high-priority action.
action = next(
    item for item in actions
    if item["priority"] == "high"
)

print("SELECTED ACTION:")
print(action["action_title"])

# Start the task.
started = update_research_action_status(
    action["id"],
    company_id,
    "in_progress"
)

print("\nSTARTED:", started)

# Complete the task.
completed = update_research_action_status(
    action["id"],
    company_id,
    "completed"
)

print("COMPLETED:", completed)

# Confirm persisted status.
updated_actions = get_research_actions(company_id)

updated_action = next(
    item for item in updated_actions
    if item["id"] == action["id"]
)

print("\nFINAL STATUS:", updated_action["status"])
print("COMPLETED AT:", updated_action["completed_at"])

print("\nUPDATED SUMMARY:")
print(get_research_action_summary(company_id))




from database.db import get_connection

with get_connection() as connection:
    result = connection.execute(
        """
        SELECT sql
        FROM sqlite_master
        WHERE type = 'table'
          AND name = 'research_actions'
        """
    ).fetchone()

print(result[0])


from database.db import get_connection

with get_connection() as connection:

    print("CURRENT ACTION RECORDS:")

    rows = connection.execute("""
        SELECT
            id,
            company_id,
            field_name,
            status,
            priority
        FROM research_actions
        ORDER BY id
    """).fetchall()

    for row in rows:
        print(tuple(row))

    print("\nACTION COUNT:")
    print(len(rows))

    print("\nFOREIGN KEY CHECK:")
    print(
        connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()
    )



from database.db import get_connection


def migrate_research_actions():

    with get_connection() as connection:

        connection.execute("PRAGMA foreign_keys = OFF")

        try:
            connection.execute("BEGIN")

            connection.execute("""
                CREATE TABLE research_actions_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    company_id INTEGER NOT NULL,

                    field_name TEXT NOT NULL,
                    action_title TEXT NOT NULL,
                    action_description TEXT NOT NULL,

                    priority TEXT NOT NULL
                        CHECK (priority IN ('high', 'medium', 'low')),

                    status TEXT NOT NULL DEFAULT 'recommended'
                        CHECK (status IN (
                            'recommended',
                            'in_progress',
                            'completed',
                            'deferred',
                            'retired'
                        )),

                    rationale TEXT,

                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    completed_at TEXT,

                    FOREIGN KEY (company_id)
                        REFERENCES companies(id)
                        ON DELETE CASCADE
                )
            """)

            connection.execute("""
                INSERT INTO research_actions_new (
                    id,
                    company_id,
                    field_name,
                    action_title,
                    action_description,
                    priority,
                    status,
                    rationale,
                    created_at,
                    updated_at,
                    completed_at
                )
                SELECT
                    id,
                    company_id,
                    field_name,
                    action_title,
                    action_description,
                    priority,
                    status,
                    rationale,
                    created_at,
                    updated_at,
                    completed_at
                FROM research_actions
            """)

            connection.execute(
                "DROP TABLE research_actions"
            )

            connection.execute("""
                ALTER TABLE research_actions_new
                RENAME TO research_actions
            """)

            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.execute("PRAGMA foreign_keys = ON")


if __name__ == "__main__":
    migrate_research_actions()
    print("Research actions migration completed.")

from database.db import get_connection

with get_connection() as connection:

    print("RECORD COUNT:")
    print(connection.execute(
        "SELECT COUNT(*) FROM research_actions"
    ).fetchone()[0])

    print("\nALLOWED STATUS CONSTRAINT:")
    schema = connection.execute("""
        SELECT sql
        FROM sqlite_master
        WHERE type = 'table'
          AND name = 'research_actions'
    """).fetchone()

    print(schema[0])

    print("\nFOREIGN KEY CHECK:")
    print(connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall())


from research.prioritization import prioritize_research
from research.action_queue import synchronize_research_actions
from database.db import get_research_actions

company_id = 1

priority_result = prioritize_research(company_id)

result = synchronize_research_actions(
    company_id,
    priority_result
)

print("SYNCHRONIZATION RESULTS")
print("-----------------------")
print(result)

print("\nCURRENT ACTIONS")

for action in get_research_actions(company_id):
    print(
        action["field_name"],
        action["priority"],
        action["status"]
    )