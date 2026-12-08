CREATE TABLE IF NOT EXISTS summary_updates (
    id           uuid PRIMARY KEY,
    ticket_id    integer NOT NULL REFERENCES tickets (id) ON DELETE CASCADE,
    requested_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    finished_at  timestamptz,
    result       jsonb
);
