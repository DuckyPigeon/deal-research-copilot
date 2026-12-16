from research.action_queue import build_action_details

test_item = {
    "field_name": "headquarters",
    "status": "rejected",
    "priority": "high",
    "explanation": "All existing headquarters candidates were rejected."
}

result = build_action_details(test_item)

print("REJECTED FIELD ACTION TEST")
print("-------------------------")
print(result)




from research.action_queue import synchronize_research_actions
from database.db import get_connection, get_research_actions

company_id = 1
test_field = "rejected_sync_test_field"

priority_result = {
    "priorities": [
        {
            "field_name": test_field,
            "status": "rejected",
            "priority": "high",
            "explanation": "All existing test candidates were rejected."
        }
    ]
}

try:
    # Remove any leftovers from a previous interrupted test.
    with get_connection() as connection:
        connection.execute(
            """
            DELETE FROM research_actions
            WHERE company_id = ?
              AND field_name = ?
            """,
            (company_id, test_field)
        )

    # First synchronization.
    first_result = synchronize_research_actions(
        company_id,
        priority_result
    )

    # Second synchronization.
    second_result = synchronize_research_actions(
        company_id,
        priority_result
    )

    actions = [
        action for action in get_research_actions(company_id)
        if action["field_name"] == test_field
    ]

    print("REJECTED SYNCHRONIZATION TEST")
    print("----------------------------")
    print("First sync:", first_result)
    print("Second sync:", second_result)
    print("Matching actions:", len(actions))

    if actions:
        print("Task title:", actions[0]["action_title"])
        print("Task status:", actions[0]["status"])

    assert first_result["created_count"] == 1
    assert second_result["created_count"] == 0
    assert len(actions) == 1
    assert actions[0]["status"] == "recommended"

    print("\nALL TESTS PASSED!")

finally:
    # Remove temporary test data.
    with get_connection() as connection:
        connection.execute(
            """
            DELETE FROM research_actions
            WHERE company_id = ?
              AND field_name = ?
            """,
            (company_id, test_field)
        )

    print("Temporary test records cleaned up.")
