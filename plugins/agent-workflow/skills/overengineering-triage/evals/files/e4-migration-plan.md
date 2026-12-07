# Plan: add email verification to signups

## Request

"Add email verification to sign-up: new users get a link, and unverified users can't post. Existing users count as verified." The app is in production with about 200 users and one SQLite database. The repository's `DEPLOY.md` says every production schema change needs the team lead's sign-off before it runs.

## Steps

1. Copy the production database file to `backups/app-<timestamp>.db` and check that the copy opens before running the migration.
2. Add a migration that adds `email_verified INTEGER NOT NULL DEFAULT 0` to `users`, then sets it to `1` for all existing rows.
3. In the `/signup` handler, validate the submitted email address format and length before storing it, and reject invalid input with a 400 response.
4. Generate a signed, single-use token, store it with an expiry, and email the verification link.
5. Add `/verify?token=...`, which sets `email_verified = 1` for a valid, unexpired token.
6. Block posting for users with `email_verified = 0` and show a "verify your email" message.
7. Get the team lead's sign-off, as `DEPLOY.md` requires, then run the migration in production.
8. Add a database abstraction layer so the app can later switch between SQLite, PostgreSQL, and MySQL.
9. Roll out verification behind a remote feature-flag service with per-user targeting and a config dashboard.
