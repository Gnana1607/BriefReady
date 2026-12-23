# Upload BriefReady to GitHub

## Before uploading

- Upload the contents of this project folder, not the ZIP file itself.
- Do not upload `.venv`, `.env`, `.streamlit/secrets.toml`, or any database file.
- The included `.gitignore` excludes local environments, secrets, and SQLite data.
- The included model file `briefready_ambiguity_baseline.joblib` is required by the app and should remain in the repository.

## GitHub website method

1. Open your empty `BriefReady` repository.
2. Choose **Add file → Upload files**.
3. Open the extracted `BriefReady_Round2_Final_v9_1` folder on your computer.
4. Select all files and folders inside it, including the hidden `.streamlit` folder and `.gitignore`, and drag them into GitHub's upload area.
5. Enter commit message: `Release BriefReady v10 design refresh`.
6. Click **Commit changes**.

If the browser does not include hidden files in the selection, make sure `.streamlit/config.toml` and `.gitignore` are uploaded separately.

## Run locally after upload

```powershell
& "C:\Python\python.exe" -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open `http://localhost:8501`.

## Deployment note

The Render blueprint is included and configures a persistent disk for SQLite at `/var/data/briefready.db`. A persistent disk requires a paid Render service plan. Do not deploy the SQLite-backed app to an ephemeral filesystem and assume saved workspaces will survive restarts. For multi-user production use, add managed PostgreSQL and authentication/authorization.
