# OMNI v5.0 — Cloud development (not released)

2026-12-28: preparation only. v4.5.0 remains the stable release. No Supabase project has been configured or connected to this code.

## Server setup pending
1. Connect an owner-controlled Supabase project; check the plan and any charges before creating resources.
2. Apply `schema.sql` through a migration after review. All snapshot writes use authenticated RPCs, with the owner derived from `auth.uid()`. No service-role key in the client.
3. Confirm email verification and configure the recovery email template to send the one-time code `{{ .Token }}`. Test actual email delivery and password reset in a separate test account; production SMTP may need additional setup.
4. Configure the project HTTPS URL and publishable key, and test cross-account denial, concurrent writers, lease expiration, refresh and recovery on the real service.
5. Wire account/login/backup/sync lifecycle into the Tk application using a serial worker and Tk-thread database transactions. Do not enable account mode or publish an EXE before live end-to-end verification.
6. Explicitly migrate local history only to a new empty account; preserve the original SQLite DB. Resolve conflicts explicitly; no last-writer-wins. Only one PC can acquire the editing lease at a time. A second device must wait for release/expiry. If a device disconnects during generation, the generation lease prevents retry until expiry. An interrupted or failed generation can still have consumed AI usage before a retry.
7. Keep ChatGPT OAuth, local AI configuration and consent strictly PC-local. Do not copy AI authentication tokens to Supabase.

## Working code
- `omni/cloud_state.py`: deterministic versioned game snapshot, allowlisted settings, atomic restore, local database separation and SQLite backup.
- `omni/cloud_client.py`: Supabase HTTPS login/signup/recovery/refresh and authenticated RPC client. Local DPAPI session persistence.
- `omni/cloud_sync.py`: lease, revision comparison, conflict-safe sync and generation guard; transport mocked in tests.
- `app.py`: local nickname setting and display in home.
- `tests/test_cloud_*.py`: snapshot, privacy, authentication transport, mock cross-PC and conflict tests. No real Supabase test yet.

**Not a released feature.** Existing stable app and auto-updater must stay unchanged until the cloud setup and UI integration are complete.
