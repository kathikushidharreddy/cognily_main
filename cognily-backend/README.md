# Cognily Backend

FastAPI backend for the Cognily AI-powered question paper generation platform.

---

## Tech Stack
- **FastAPI** + **Uvicorn**
- **PostgreSQL** + **SQLAlchemy**
- **Alembic** migrations
- **JWT** authentication (python-jose)
- **bcrypt** password hashing (passlib)
- **pypdf** + **docx2txt** for file extraction
- **pandas** for analytics & CSV export

---

## Project Structure

```
backend/
  app/
    main.py              # FastAPI app, CORS, router registration
    config.py            # Pydantic settings from .env
    db.py                # SQLAlchemy engine + session
    models/              # SQLAlchemy ORM models
    schemas/             # Pydantic request/response schemas
    routers/             # Route handlers
    services/            # Business logic
      intelligence.py    # Bloom + difficulty classification
      extractor.py       # PDF/DOCX text extraction & parsing
      job_store.py       # In-memory job tracker
    core/
      security.py        # JWT + bcrypt helpers
      deps.py            # FastAPI dependency injection
  uploads/
    papers/              # Uploaded question paper files
    materials/           # Uploaded material files
  alembic/               # Database migrations
  requirements.txt
  .env.example
```

---

## Setup & Run

### 1. Clone and install

```bash
cd cognily-backend
python -m venv venv
source venv/bin/activate        # Windows: venv\\Scripts\\activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your PostgreSQL credentials and secret key
```

### 3. Create PostgreSQL database

```bash
psql -U postgres -c "CREATE DATABASE cognily;"
```

### 4. Run the server

```bash
uvicorn app.main:app --reload --port 8000
```

The backend auto-creates all tables on first startup.

### 5. (Optional) Alembic migrations

```bash
alembic revision --autogenerate -m "initial"
alembic upgrade head
```

---

## API Reference

### Auth
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register-college` | Register a new college + admin |
| POST | `/api/auth/register-user` | Register faculty/admin under a college |
| POST | `/api/auth/login` | Login → JWT token |

### Ingest
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/ingest/papers` | Upload question paper PDFs/DOCXs |
| POST | `/api/ingest/materials` | Upload material files |
| POST | `/api/ingest/commit` | Save extracted questions to DB |
| GET  | `/api/jobs/{job_id}` | Poll extraction job status |

### Questions
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/questions` | List with filters (unit, marks, difficulty, bloom) |
| PATCH | `/api/questions/{id}` | Inline edit |
| GET | `/api/questions/export.csv` | Export filtered CSV |

### Search
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/search/questions` | Keyword + filter search |
| POST | `/api/search/materials` | Material search (placeholder) |

### Blueprints
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/blueprints` | Create blueprint |
| GET | `/api/blueprints` | List blueprints |
| GET | `/api/blueprints/{id}` | Get blueprint |
| PATCH | `/api/blueprints/{id}` | Update blueprint |
| DELETE | `/api/blueprints/{id}` | Delete blueprint |

### Papers
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/papers/generate` | Generate paper from blueprint |
| GET | `/api/papers/{id}` | Get saved paper |

### Analytics
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/analytics/overview` | Totals |
| GET | `/api/analytics/bloom-distribution` | Bloom level counts |
| GET | `/api/analytics/difficulty-distribution` | Difficulty counts |
| GET | `/api/analytics/unit-coverage` | Questions per unit |

---

## Frontend Integration

Set `VITE_API_BASE=http://localhost:8000` in your frontend `.env` file.

All protected routes require an `Authorization: Bearer <token>` header.
The frontend `authContext.tsx` should be updated to call real API endpoints.
See the `authContext.real.tsx` example included in this repo.

---

## Sample Request/Response

### POST /api/auth/login
**Request:**
```json
{ "email": "admin@myuni.edu", "password": "secret123" }
```
**Response:**
```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "full_name": "My Uni Admin",
    "email": "admin@myuni.edu",
    "role": "admin",
    "college_id": 1,
    "college_name": "My University",
    "college_code": "MYUN001"
  }
}
```

### POST /api/papers/generate
**Request:**
```json
{
  "title": "CS301 End Sem 2025",
  "blueprint_json": {
    "total_marks": 100,
    "sections": [
      { "name": "Section A", "marks_per_question": 2, "count": 10 },
      { "name": "Section B", "marks_per_question": 10, "count": 8 }
    ],
    "or_questions": true
  }
}
```
**Response:**
```json
{
  "id": 1,
  "title": "CS301 End Sem 2025",
  "paper_json": {
    "sections": [...],
    "or_questions": [...]
  },
  "metrics_json": {
    "total_marks": 100,
    "difficulty": { "Easy": 4, "Medium": 8, "Hard": 6 },
    "bloom": { "Remember": 2, "Apply": 5, ... }
  }
}
```
