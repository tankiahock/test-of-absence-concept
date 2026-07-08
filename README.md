# Student Absence Consolidation — Streamlit Prototype

A quick-deploy front end for testing the data-entry and weekly-consolidation
flow, backed by a **test** Google Sheet. This is a prototype for trying out
the UX and logic — the plan is to move back to the Apps Script version
(`Code.gs`) for the real staff-facing deployment.

**Do not connect this to a Sheet with real student data.** It has no login
restriction and runs outside your school's Google Workspace domain.

## 1. Create a test Google Sheet
- New Sheet, name it exactly `Student Absence Tracker (TEST)` (or change
  `SHEET_NAME` in `app.py` to match whatever you call it).
- Leave it empty — the app creates the `Absence Records` tab and headers
  automatically on first run.

## 2. Create a Google Cloud service account
This gives the Streamlit app its own machine identity to read/write the
Sheet, separate from your personal Google login.

1. Go to console.cloud.google.com → create a project (or use an existing one).
2. Enable the **Google Sheets API** and **Google Drive API** for that project.
3. IAM & Admin → Service Accounts → Create service account. Any name is fine.
4. On the created service account → Keys → Add key → Create new key → JSON.
   This downloads a JSON file — treat it like a password.
5. Open the JSON file and note the `client_email` value
   (looks like `xxxx@your-project.iam.gserviceaccount.com`).
6. Go to your test Google Sheet → Share → paste that service account email
   → give it **Editor** access.

## 3. Run locally (optional, to test before deploying)
```bash
git clone <your-repo-url>
cd <your-repo>
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# edit .streamlit/secrets.toml and paste in the values from your
# downloaded service account JSON file

streamlit run app.py
```

## 4. Push to GitHub
```bash
git init
git add .
git commit -m "Absence consolidation prototype"
git branch -M main
git remote add origin <your-repo-url>
git push -u origin main
```
`.gitignore` already excludes `.streamlit/secrets.toml` so your key won't be
committed. Double-check `git status` before your first push if you're unsure.

## 5. Deploy on Streamlit Community Cloud
1. Go to share.streamlit.io → sign in → "New app".
2. Pick your GitHub repo, branch `main`, main file path `app.py`.
3. Before (or after) deploying, go to **App settings → Secrets** and paste
   in the *same* contents as your local `secrets.toml` (the `[gcp_service_account]`
   block with your real values).
4. Deploy. You'll get a shareable `*.streamlit.app` URL.

## What's intentionally left out of this prototype
- **Authentication / domain restriction** — anyone with the URL can use it.
  Fine for testing with dummy data; not fine for production.
- **Email sending** — the "Weekly Digest Preview" tab shows the same
  grouped view the Apps Script version emails out, but doesn't send anything.
- **Scheduling** — there's no automatic weekly trigger. Streamlit Cloud
  doesn't run background cron jobs; that's one more reason this is best
  suited as a UX/logic testbed rather than the final deployment.

## Mapping back to the Apps Script version
| Streamlit prototype | Apps Script (`Code.gs`) |
|---|---|
| `derive_level()` | `deriveLevel()` |
| `parse_students()` | `parseStudents()` |
| "Weekly Digest Preview" tab grouping | `buildDigestHtml_()` |
| Google Sheet columns | Same `HEADERS` / same sheet structure |

Because the column structure matches, anything you validate here (e.g. a
better level-detection regex, extra fields) can be ported straight back
into `Code.gs` once you're happy with it.
