# VisionText-AI
AI-powered Image Understanding and Analysis Platform

VisionText AI is a FastAPI backend for image uploads, user authentication, OTP
verification, and multi-agent image analysis. It stores application data in
SQLite and uploads in `backend/uploads/`.

## Requirements

- Python 3.10 or newer
- Ollama for the default `ollama` provider
- Optional API keys for OpenAI or Anthropic
- An SMTP account for OTP and welcome email delivery

## Setup

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and set at least `SESSION_SECRET_KEY`. Generate a local secret with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

For the default provider, install Ollama and pull the vision model used by the
application:

```bash
ollama pull qwen2.5vl:3b
```

The server also tries to start the local Ollama executable automatically. If
Ollama is unavailable or not in `PATH`, start it separately with
`ollama serve`.

## Environment variables

| Variable | Required | Purpose |
| --- | --- | --- |
| `SESSION_SECRET_KEY` | Yes | Signs session cookies. The server exits at startup when this is missing. |
| `MAX_UPLOAD_SIZE_MB` | No | Maximum upload size; defaults to `5`. |
| `OPENAI_API_KEY` | OpenAI provider | Enables provider `openai`. |
| `OPENAI_MODEL` | No | OpenAI model; defaults to `gpt-4.1-mini`. |
| `ANTHROPIC_API_KEY` | Claude provider | Enables provider `claude`. |
| `ANTHROPIC_MODEL` | No | Anthropic model; defaults to `claude-sonnet-4-5`. |
| `SMTP_SERVER` | Email delivery | SMTP hostname. |
| `SMTP_PORT` | No | Must be `465` or `587`; defaults to `587`. |
| `SMTP_USERNAME` | Email delivery | SMTP account username. |
| `SMTP_PASSWORD` | Email delivery | SMTP account password or app password. |
| `SMTP_SENDER_NAME` | No | Sender display name; defaults to `VisionText AI`. |

## Run

Start the API from the repository root:

```bash
uvicorn backend.app.main:app --reload
```

The server is available at `http://127.0.0.1:8000`. Interactive API
documentation is served by FastAPI at `/docs`.

## Main API routes

| Route | Method | Purpose |
| --- | --- | --- |
| `/health` | GET | Basic health status |
| `/upload-image` | POST | Validate and store an image |
| `/images` | GET | List uploaded images |
| `/auth/register` | POST | Register an email account |
| `/auth/login` | POST | Log in and create a session |
| `/auth/me` | GET | Read the current session user |
| `/auth/verify-otp` | POST | Verify an account or password-reset OTP |
| `/auth/resend-otp` | POST | Resend an OTP |
| `/auth/forgot-password/` | POST | Start password recovery |
| `/auth/reset-password/` | POST | Complete password recovery |
| `/analyze-image` | POST | Analyze an uploaded image |

`/analyze-image` accepts `file`, optional `prompt`, and `provider` form/query
fields. Supported providers are `ollama` (the default), `openai`, and `claude`.
Uploads accept JPEG, PNG, and WebP.

## Database and maintenance scripts

The SQLite database is created at `visiontext.db` in the repository root the
first time the application starts. Utility scripts can be run from the
repository root:

```bash
python -m backend.app.check_database
python -m backend.app.inspect_otp_status
python -m backend.app.test_registration_validation
python -m backend.app.test_login_credentials
python -m backend.app.test_email
```

These are interactive or diagnostic scripts rather than a pytest test suite.
