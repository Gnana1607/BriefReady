# Publish BriefReady v11.8.1 to the existing public GitHub repository

Repository: https://github.com/Gnana1607/BriefReady

Publishing is intentionally deferred until the team leader explicitly approves the final source and the target deployment checks. The v11.8.1 ZIP is a local candidate; do not upload an earlier v11.x archive.

## Before publishing

1. Extract `BriefReady_Round3_v11_8_1_Final_Submission_Candidate.zip`.
2. Open the extracted `BriefReady_Round3_FINAL` folder.
3. Upload the **contents** of that folder to the existing repository root; do not upload the ZIP as the only repository file.
4. Include hidden files and folders such as `.gitignore`, `.github/workflows/tests.yml` and `.streamlit/config.toml`.
5. Do not upload `.venv`, `venv`, `.env`, `.streamlit/secrets.toml`, local databases, or credentials.
6. Keep `briefready_ambiguity_baseline.joblib`; it is required by the application.

## Commit

Suggested commit message:

`Release BriefReady v11.8.1 — client clarification portal and Round 3 hardening`

After publishing, verify that the repository root README says v11.8.1, `RELEASE_NOTES_v11_8.md`, the client-portal tests, the PostgreSQL integration test and `.github/workflows/tests.yml` are present, and the latest commit is visible on the default branch.

## Deployment

The deployed application must run the same v11.8.1 source. For a hosted multi-user deployment, configure a managed PostgreSQL `DATABASE_URL` and keep `BRIEFREADY_REQUIRE_AUTH=true`. The GitHub Actions workflow provisions PostgreSQL 16 for an integration test; verify that the workflow passes after the push. Also verify that the hosted app retains projects after a restart/redeploy and that two accounts cannot access each other's projects.

The login page displays judge/demo credentials when the configured shared account can be initialized. This is a shared account; use synthetic data only. Judges should create a separate account for isolated testing.

## Client response portal

A project owner must save the workspace and select **Save and create client answer link**. The generated seven-day URL can be sent to the client. It exposes only open clarification questions. Creating a replacement link revokes the previous link. The owner must review and apply every client response before it changes the requirements.
