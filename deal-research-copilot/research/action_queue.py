
from database.db import get_connection


def build_action_details(item):
    """
    Convert a research priority into an actionable analyst task.
    """
    field_name = item["field_name"]
    status = item["status"]
    priority = item["priority"]

    if status == "missing":
        return {
            "title": f"Research {field_name.replace('_', ' ')}",
            "description": (
                f"Identify reliable public-source evidence for "
                f"{field_name.replace('_', ' ')}. "
                "Capture the source and supporting evidence for analyst review."
            ),
            "rationale": item["explanation"]
        }

    if status == "pending":
        field_label = field_name.replace("_", " ")

        if field_name == "product_service_candidate":
            field_label = "products and services"

        return {
            "title": f"Review {field_label} candidates",
            "description": (
                f"Review existing candidates for {field_label}. "
                "Assess relevance, source reliability, and supporting "
                "evidence before collecting additional material."
            ),
            "rationale": item["explanation"]
        }

    if status == "rejected":
        field_label = field_name.replace("_", " ")

        return {
            "title": f"Find alternative evidence for {field_label}",
            "description": (
                f"Identify alternative reliable public sources for "
                f"{field_label}. Existing candidates were rejected, "
                "so investigate new evidence rather than repeating "
                "the previous review."
            ),
            "rationale": item["explanation"]
        }

    return None



def generate_research_actions(company_id, priority_result):
    """
    Generate research actions from the current prioritization output.

    Existing active, completed, and deferred tasks are preserved.
    """
    created_count = 0

    with get_connection() as connection:
        for item in priority_result["priorities"]:

            if item["status"] not in ("missing", "pending"):
                continue

            details = build_action_details(item)

            if not details:
                continue

            existing = connection.execute(
                """
                SELECT id
                FROM research_actions
                WHERE company_id = ?
                  AND field_name = ?
                """,
                (company_id, item["field_name"])
            ).fetchone()

            if existing:
                continue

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
                VALUES (?, ?, ?, ?, ?, 'recommended', ?)
                """,
                (
                    company_id,
                    item["field_name"],
                    details["title"],
                    details["description"],
                    item["priority"],
                    details["rationale"]
                )
            )

            created_count += 1

    return {
        "created_count": created_count
    }


def synchronize_research_actions(company_id, priority_result):
    """
    Synchronize research actions with current research priorities.

    Preserves completed, deferred, and in-progress tasks.
    Retires recommended tasks when their research field becomes complete.
    """

    created_count = 0
    updated_count = 0
    retired_count = 0

    with get_connection() as connection:

        for item in priority_result["priorities"]:

            field_name = item["field_name"]
            research_status = item["status"]

            existing = connection.execute(
                """
                SELECT *
                FROM research_actions
                WHERE company_id = ?
                  AND field_name = ?
                """,
                (company_id, field_name)
            ).fetchall()

            if research_status == "complete":

                for action in existing:

                    if action["status"] == "recommended":

                        changes_detected = (
                            action["action_title"] != details["title"]
                            or action["action_description"] != details["description"]
                            or action["priority"] != item["priority"]
                            or action["rationale"] != details["rationale"]
                        )

                        if not changes_detected:
                            continue

                        connection.execute(
                            """
                            UPDATE research_actions
                            SET
                                action_title = ?,
                                action_description = ?,
                                priority = ?,
                                rationale = ?,
                                updated_at = CURRENT_TIMESTAMP
                            WHERE id = ?
                            """,
                            (
                                details["title"],
                                details["description"],
                                item["priority"],
                                details["rationale"],
                                action["id"]
                            )
                        )

                        updated_count += 1


            if research_status not in ("missing", "pending", "rejected"):
                continue

            details = build_action_details(item)

            if not details:
                continue

            active_actions = [
                action for action in existing
                if action["status"] in (
                    "recommended",
                    "in_progress",
                    "completed",
                    "deferred"
                )
            ]

            if not active_actions:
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
                    VALUES (?, ?, ?, ?, ?, 'recommended', ?)
                    """,
                    (
                        company_id,
                        field_name,
                        details["title"],
                        details["description"],
                        item["priority"],
                        details["rationale"]
                    )
                )

                created_count += 1
                continue

            for action in existing:

                if action["status"] == "recommended":

                    connection.execute(
                        """
                        UPDATE research_actions
                        SET
                            action_title = ?,
                            action_description = ?,
                            priority = ?,
                            rationale = ?,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                        """,
                        (
                            details["title"],
                            details["description"],
                            item["priority"],
                            details["rationale"],
                            action["id"]
                        )
                    )

                    updated_count += 1

    return {
        "created_count": created_count,
        "updated_count": updated_count,
        "retired_count": retired_count
    }
