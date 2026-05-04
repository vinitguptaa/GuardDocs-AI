# GuardianDocs AI

GuardianDocs AI is a Flask full-stack document platform inspired by Google Docs, Notion, and Dropbox Paper. It includes live document synchronization, role-based access, AI summaries, an in-document assistant, QR access, version history, time locks, and tamper detection.

## Features

- Signup, login, logout, forgot password token flow, email verification token support
- Owner, editor, viewer, and admin role logic
- SQLAlchemy database models for users, documents, versions, permissions, notifications, QR codes, AI summaries, activity logs, and security logs
- Real-time document collaboration with Flask-SocketIO
- Auto-save, typing indicators, and multi-user update broadcasts
- PDF/text upload with text extraction through `pdfplumber`
- AI summary and assistant routes using OpenAI when `OPENAI_API_KEY` is set, with a local fallback when it is not
- Time-locked and expiry-based access rules
- Self-destruct access option for external viewers
- Hash-based integrity checks, PDF metadata review, and authenticity status labels
- Dynamic QR codes that point to the live document, not a static file copy
- Version history with restore support
- Responsive SaaS dashboard with dark/light mode

## Project Structure

```text
GuardianDocs AI/
├── app.py
├── requirements.txt
├── README.md
├── ai/
│   └── assistant.py
├── database/
│   ├── schema.sql
│   └── guardiandocs.db
├── models/
│   └── __init__.py
├── qr/
│   └── generator.py
├── routes/
│   ├── ai_routes.py
│   ├── auth.py
│   ├── documents.py
│   ├── main.py
│   └── security_routes.py
├── static/
│   ├── css/style.css
│   └── js/
│       ├── app.js
│       └── editor.js
├── templates/
│   ├── auth/
│   ├── documents/
│   ├── security/
│   └── settings/
├── uploads/
├── utils/
│   └── documents.py
└── websocket/
    └── events.py
```

## Setup

1. Create a virtual environment.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies.

```powershell
pip install -r requirements.txt
```

3. Optional environment variables.

```powershell
$env:SECRET_KEY="replace-with-a-long-random-secret"
$env:DATABASE_URL="postgresql+psycopg2://user:password@localhost:5432/guardiandocs"
$env:OPENAI_API_KEY="sk-..."
$env:OPENAI_MODEL="gpt-4o-mini"
```

If `DATABASE_URL` is not set, the app uses local SQLite at `database/guardiandocs.db`. For MySQL, use a URL like `mysql+pymysql://user:password@localhost/guardiandocs`.

4. Run the application.

```powershell
python app.py
```

Open `http://127.0.0.1:5000`.

## How The Main Systems Work

Authentication uses Flask-Login sessions, Werkzeug password hashing, CSRF tokens, and SQLAlchemy parameterized queries.

Real-time sync uses Socket.IO rooms named per document. When an editor changes a document, the server checks permissions, saves a version, updates the current hash, and broadcasts the latest content to everyone else in that document.

AI summaries and assistant answers live in `ai/assistant.py`. With `OPENAI_API_KEY`, requests go to OpenAI. Without a key, the app uses deterministic local text summarization so development still works.

Tamper detection compares stored hashes with the current document/file hash and inspects PDF metadata. Results are shown as `VERIFIED`, `MODIFIED`, or `SUSPICIOUS`, and high-risk events are written to security logs.

Dynamic QR codes store a secure token in the database. The QR opens `/documents/qr/<token>`, which redirects to the current live document after validating expiry.

Time locks are enforced in `utils/documents.py` through `can_view` and `can_edit`. Documents and individual permissions can have unlock and expiry times.

## Production Notes

- Put Flask behind a production WSGI/Socket.IO server and HTTPS reverse proxy.
- Use PostgreSQL or MySQL for multi-user deployments.
- Store uploads and QR images in cloud object storage for horizontal scaling.
- Configure a real email provider for verification and password-reset delivery.
- Replace the simple local rate-limiting placeholder with Redis-backed Flask-Limiter for public deployments.
- Use object-level encryption for sensitive files and manage keys through a vault.
- Run database migrations with Alembic/Flask-Migrate before changing schema in production.

## Beginner-Friendly Flow

1. Sign up.
2. Create or upload a document from the dashboard.
3. Open the editor in two browser windows.
4. Type in one window and watch the other update.
5. Use the AI panel to summarize or ask questions.
6. Generate a QR code from the document QR page.
7. Use Verify to check authenticity and write security events.
