from psycopg.types.json import Jsonb

from app import repo, rules


def calculate(conn, moment):
    categories = repo.list_categories(conn)
    tickets = repo.all_tickets_for_summary(conn)
    first_replies = {}
    for reply in repo.all_staff_replies(conn):
        known = first_replies.get(reply["ticket_id"])
        if known is None or reply["created_at"] < known:
            first_replies[reply["ticket_id"]] = reply["created_at"]
    return rules.summarize(categories, tickets, first_replies, moment)


def create_update(conn, update_id, ticket_id):
    return conn.execute(
        """
        INSERT INTO summary_updates (id, ticket_id) VALUES (%s, %s)
        ON CONFLICT (id) DO NOTHING
        RETURNING id, ticket_id, requested_at, finished_at, result
        """,
        (update_id, ticket_id),
    ).fetchone()


def find_update(conn, ticket_id, update_id):
    return conn.execute(
        """
        SELECT id, ticket_id, requested_at, finished_at, result
        FROM summary_updates WHERE ticket_id = %s AND id = %s
        """,
        (ticket_id, update_id),
    ).fetchone()


def finish_update(conn, update_id):
    update = conn.execute(
        """
        SELECT id, ticket_id, requested_at, finished_at, result
        FROM summary_updates WHERE id = %s FOR UPDATE
        """,
        (update_id,),
    ).fetchone()
    if update is None or update["finished_at"] is not None:
        return update, False

    result = calculate(conn, update["requested_at"])
    update = conn.execute(
        """
        UPDATE summary_updates SET result = %s, finished_at = clock_timestamp()
        WHERE id = %s
        RETURNING id, ticket_id, requested_at, finished_at, result
        """,
        (Jsonb(result), update_id),
    ).fetchone()
    return update, True
