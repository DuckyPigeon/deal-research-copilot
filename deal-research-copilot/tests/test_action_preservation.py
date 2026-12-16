
from database.db import get_connection, get_research_actions
from research.action_queue import synchronize_research_actions

company_id = 1

test_actions = {
    "preserve_test_in_progress": "in_progress",
    "preserve_test_completed": "completed",
    "preserve_test_deferred": "deferred"
}

try:
    with get_connection() as connection:
        for field_name, status in test_actions.items():
            connection.execute(
                """
                DELETE FROM research_actions
                WHERE company_id = ? AND field_name = ?
                """,
                (company_id, field_name)
            )

            connection.execute(
                """
                INSERT INTO research_actions (
                    company_id,
                    field_name,
                    action_title,
                    action_description,
                    priority,
                    status,
                    rationale
                )
                VALUES (?, ?, ?, ?, 'medium', ?, 'Preservation test')
                """,
                (
                    company_id,
                    field_name,
                    f"Test {field_name}",
                    "Temporary preservation test.",
                    status
                )
            )

    priority_result = {
        "priorities": [
            {
                "field_name": field_name,
                "status": "pending",
                "priority": "high",
                "explanation": "Preservation test."
            }
            for field_name in test_actions
        ]
    }

    result = synchronize_research_actions(
        company_id,
        priority_result
    )

    actions = {
        action["field_name"]: action["status"]
        for action in get_research_actions(company_id)
        if action["field_name"] in test_actions
    }

    print("ANALYST STATUS PRESERVATION TEST")
    print("--------------------------------")
    print("Synchronization:", result)

    for field_name, expected_status in test_actions.items():
        actual_status = actions.get(field_name)
        print(field_name, "=>", actual_status)
        assert actual_status == expected_status

    print("\nALL TESTS PASSED!")

finally:
    with get_connection() as connection:
        for field_name in test_actions:
            connection.execute(
                """
                DELETE FROM research_actions
                WHERE company_id = ? AND field_name = ?
                """,
                (company_id, field_name)
            )

    print("Temporary test records cleaned up.")
