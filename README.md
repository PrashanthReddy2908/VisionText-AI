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

## Technology Stack

- **Backend:** FastAPI and Python
- **Database:** SQLite
- **Authentication:** Signed cookies and Argon2 password/OTP hashing
- **Image processing:** Pillow
- **Local AI:** Ollama with `qwen2.5vl:3b`
- **Hosted AI:** OpenAI and Anthropic Claude SDKs
- **Email:** SMTP over SSL or STARTTLS through `aiosmtplib`
- **Validation:** Pydantic and Pillow

## Project Structure

```text
backend/
  app/
    agents/          # Coordinator, vision, OCR, data, verification, and report agents
    ai_providers/    # Ollama, OpenAI, and Claude integrations
    ai_service.py    # Multi-agent analysis workflow
    auth_service.py  # Password and OTP hashing
    database.py      # SQLite schema and data access
    email_service.py # OTP and welcome email delivery
    image_service.py # Image validation and storage
    main.py          # FastAPI application startup
    routes.py        # API endpoints
  uploads/           # Stored uploaded images
.env.example         # Environment variable template
README.md
requirements.txt
visiontext.db        # Created automatically at first startup
```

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

## API Examples

Check the service:

```bash
curl http://127.0.0.1:8000/health
```

Upload an image:

```bash
curl -F "file=@/path/to/image.jpg" \
  http://127.0.0.1:8000/upload-image
```

Analyze an image with the default Ollama provider:

```bash
curl -F "file=@/path/to/image.jpg" \
  -F "provider=ollama" \
  -F "prompt=Read all text and summarize the important details" \
  http://127.0.0.1:8000/analyze-image
```

Analyze the same image with OpenAI:

```bash
curl -F "file=@/path/to/image.jpg" \
  -F "provider=openai" \
  -F "prompt=Describe the image and extract readable text" \
  http://127.0.0.1:8000/analyze-image
```

The analysis response includes the selected provider, the agent execution plan,
and a structured report:

```json
{
  "success": true,
  "filename": "image.jpg",
  "result": {
    "provider": "ollama",
    "agent_plan": {
      "routing_method": "hybrid",
      "agents": {
        "vision": true,
        "ocr": true,
        "data": false,
        "verification": true,
        "report": true
      },
      "status": "plan_created"
    },
    "report": {
      "title": "Image Understanding Report",
      "sections": {
        "image_understanding": {},
        "extracted_text": {},
        "data_analysis": null,
        "verification": {}
      },
      "status": "completed"
    },
    "status": "completed"
  }
}
```

The exact agent and report content depends on the provider, image, and prompt.

## Project Report

### Objective

VisionText AI is designed as a local-first, AI-assisted image understanding
platform. The project combines FastAPI services, a SQLite-backed application
store, authentication workflows, and specialized AI agents to transform an
uploaded image into a structured analysis report.

### System Architecture

The application is organized into the following layers:

| Layer | Responsibility |
| --- | --- |
| API | FastAPI routes for health checks, uploads, authentication, and image analysis |
| Storage | SQLite tables for users, OTP records, and uploaded image metadata |
| File handling | JPEG, PNG, and WebP validation, image metadata extraction, and local upload storage |
| AI orchestration | Hybrid routing of vision, OCR, data, verification, and report agents |
| Providers | Ollama for local analysis; OpenAI and Anthropic Claude for hosted analysis |

The analysis workflow is:

1. Validate and identify the uploaded image.
2. Send the image to the selected AI provider.
3. Use prompt keywords and vision findings to enable OCR or chart/data analysis.
4. Verify the collected findings against the original image.
5. Return a structured report containing vision, text, data, and verification sections.

### Implemented Features

- Image upload validation with configurable size limits, duplicate detection,
  SHA-256 hashing, metadata extraction, and local file storage.
- Account registration and login with password hashing, signed session cookies,
  and email-based OTP verification.
- Password recovery through OTP verification and reset endpoints.
- SMTP email delivery for registration and password-reset OTPs.
- Ollama startup detection and a `qwen2.5vl:3b` local vision workflow.
- OpenAI and Anthropic Claude provider integrations.
- Hybrid agent routing for general vision analysis, OCR, and chart/data
  analysis.
- Verification and structured report generation.
- Actionable provider configuration and connection errors.
- Interactive OpenAPI documentation at `/docs`.

### Provider Availability

| Provider | Availability | Configuration |
| --- | --- | --- |
| Ollama | Local/default provider | Install Ollama, run `ollama serve`, and pull `qwen2.5vl:3b` |
| OpenAI | Optional hosted provider | Set `OPENAI_API_KEY` and optionally `OPENAI_MODEL` |
| Claude | Optional hosted provider | Set `ANTHROPIC_API_KEY` and optionally `ANTHROPIC_MODEL` |

The API remains available if Ollama is not running. Ollama-dependent analysis
requests return a `503` response with instructions to start Ollama or configure
an alternative provider. Missing OpenAI or Anthropic credentials also return
actionable `503` responses instead of starting the application with a provider
failure.

### Validation Status

The project has been checked for Python syntax and application import
compatibility. Existing diagnostics also cover database inspection, OTP status,
registration validation, login credentials, and email delivery.

### Security and Operational Notes

- Keep `.env` private and never commit API keys or SMTP passwords.
- Generate a unique, high-entropy `SESSION_SECRET_KEY` for each environment.
- Rotate secrets if they are exposed or accidentally committed.
- The uploaded image limit defaults to 5 MB and applies to HTTP uploads.
- Password and OTP values are hashed before storage; OTPs expire after five
  minutes.
- Session cookies are signed and expire after eight hours.
- Duplicate uploads are detected using SHA-256 content hashes.
- External provider data handling should follow the provider's terms and the
  privacy requirements of your organization.
- SQLite is suitable for development and small deployments, but production
  deployments should use managed storage and migrations as capacity grows.
- Review CORS, HTTPS, secret management, rate limiting, and email abuse
  protections before exposing the API to the internet.

Before a deployment or major release, run these checks again and confirm provider
availability with real image requests:

```bash
python -m compileall backend
python -m backend.app.test_registration_validation
python -m backend.app.test_login_credentials
python -m backend.app.test_email
python -m backend.app.check_database
python -m backend.app.inspect_otp_status
```

The scripts above are diagnostic utilities; they are not a complete automated
test suite.

### Current Limitations

- The backend uses local SQLite storage and should not be treated as a
  horizontally scalable production database.
- Phone/SMS registration is not implemented.
- SMTP settings are environment-dependent and email delivery may require an app
  password or provider-specific configuration.
- There is no dedicated frontend in this repository; the API is currently
  exercised through FastAPI docs or direct HTTP clients.
- Provider behavior depends on network access, model availability, API quotas,
  and external service configuration.
- Automated test coverage is limited, and provider integrations require live
  credentials or a running local model for end-to-end verification.

### Future Improvements

- Add a comprehensive automated test suite for API, authentication, storage,
  and provider behavior.
- Add persistent provider health reporting and readiness checks.
- Add SMS/phone verification.
- Add background processing for large analysis jobs.
- Introduce containerized deployment and migration-based database management.
- Add a frontend and progress reporting for long-running image analysis.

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
