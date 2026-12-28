# OMNI v5.0 — Cloud accounts

2026-12-28: Supabase Free project `omni` connected. The schema and lightweight heartbeat migrations have been applied. SQL transaction tests with rolled-back synthetic identities verified writer exclusivity, generation locking, optimistic revisions, snapshot restoration, grants, and account isolation. The owner confirmed signup/login and AI connection; a read-only aggregate check verified 3 knowledge entries and 2 growth entries saved to the actual cloud account.

## Account and data behavior
- Email/password signup, login, recovery via original email link or OTP, and Windows DPAPI session persistence.
- A fresh account may explicitly copy local history. The original local SQLite DB stays unchanged; an additional backup is created before switching when local history exists. Existing cloud data is never automatically merged with local history.
- Each account gets a separate SQLite database. Cloud snapshots contain game tables and shared nickname/navigation settings, not AI tokens or AI consent.
- A new PC must select account login or explicit local mode before automatic generation. Only one PC may edit at a time; another waits for logout/exit or lease expiration. Generation locks expire after a crash; a failed/interrupted AI call may still consume usage.
- A revision conflict never silently overwrites a local or remote record.
- Supabase default SMTP only sends to organization team addresses, limited to 2 emails per hour; other users require custom SMTP or an email hook. No paid plan or service was enabled.
- The default recovery mail link can be pasted in the app without changing templates. Do not share recovery links or tokens.
- Actual cross-PC restore, automatic login after restart, reset email delivery and password recovery remain pending owner verification. The owner authorized v5.0 release after successful cloud login and AI connection; avoid treating these pending flows as verified.

## Development
`omni/cloud_state.py`, `omni/cloud_client.py`, `omni/cloud_sync.py`, `omni/cloud_ui.py`, `omni/cloud_config.py`: versioned snapshots, public-key authentication, server-side leases, account lifecycle UI, and PC-local credential storage. `schema.sql`: complete database migration for a fresh project.

70 tests run locally, 68 passed, 2 skipped (GUI display and Windows DPAPI unavailable). The cloud UI currently makes lease/snapshot requests on the Tk thread; network latency and Windows rendering require further verification and optimization as a follow-up improvement.

Release: v5.0.0. Windows CI must pass before the GitHub release is published.
