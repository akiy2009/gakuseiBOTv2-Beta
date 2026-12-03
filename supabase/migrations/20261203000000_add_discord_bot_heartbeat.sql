-- Extend the operational heartbeat table for the Discord Bot runtime.
-- The external GitHub Actions watchdog reads this row to detect a stopped process.
alter table public.ops_heartbeat
    drop constraint if exists ops_heartbeat_key_check;

alter table public.ops_heartbeat
    add constraint ops_heartbeat_key_check
    check (key in ('github-actions', 'discord-bot'));

alter table public.ops_heartbeat
    drop constraint if exists ops_heartbeat_check_type_check;

alter table public.ops_heartbeat
    add constraint ops_heartbeat_check_type_check
    check (check_type in ('scheduled', 'monday_weekly', 'bot_runtime'));

-- Existing RLS and service_role-only grants remain in force.
