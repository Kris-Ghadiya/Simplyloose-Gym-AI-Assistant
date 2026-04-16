# 🏋️ Gym ERP — AI-Powered Management System

> A full-stack, production-grade Gym ERP application with a deeply integrated AI chatbot that understands natural language and operates across **152 database tables**. Built with **FastAPI**, **React**, and **OpenAI GPT**.

---

## 📋 Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Backend Setup](#backend-setup)
  - [Frontend Setup](#frontend-setup)
- [Environment Variables](#environment-variables)
- [API Reference](#api-reference)
- [AI Chatbot](#ai-chatbot)
- [Authentication & RBAC](#authentication--rbac)
- [Dynamic CRUD Engine](#dynamic-crud-engine)
- [Database Schema](#database-schema)
- [Testing](#testing)
- [Deployment](#deployment)
- [License](#license)

---

## Overview

Gym ERP is a comprehensive gym and fitness center management platform that replaces traditional dashboard-heavy UIs with a **conversational AI assistant**. Users interact with the system via natural language — querying members, generating revenue reports, registering memberships, adding inventory, and more — all through a single chat interface.

The AI layer uses a **dual-strategy intent detection pipeline**: an OpenAI GPT-powered classifier (primary) with an automatic fallback to a rule-based regex engine (when no API key is configured). The LLM **never generates SQL** — it only classifies intents. All data access flows through validated, parameterized service functions.

---

## Key Features

| Category | Features |
|---|---|
| **AI Chatbot** | Natural language queries, intent detection (LLM + rule-based fallback), dynamic form generation, chart/table/summary responses |
| **Membership** | Member CRUD, plan management, registration, renewal, expiration tracking |
| **Classes** | Class scheduling, member registration/unregistration, capacity management |
| **Revenue** | Monthly/yearly revenue reports, payment history, category breakdowns, interactive charts |
| **Inventory** | Product management, stock adjustments, supplier tracking, cost/price management |
| **Employees** | Employee directory, attendance tracking, role-based access |
| **Health** | Body assessments (25+ metrics), calorie stats, exercise library, workout logging |
| **Dynamic System** | Universal CRUD for all 152 tables, auto-generated forms from schema introspection, cascading relational inserts |
| **Security** | JWT authentication, bcrypt/MD5/plaintext password support, role-based access control (Admin/Member/Guest), per-request audit logging |
| **Guest Mode** | Read-only exploration without an account — write operations are gracefully blocked with sign-in prompts |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                       FRONTEND (React + Vite)               │
│  ┌──────────┐  ┌──────────┐  ┌────────────┐  ┌───────────┐ │
│  │LoginPage │  │ ChatPage │  │DynamicForm │  │ Dashboard │ │
│  └──────────┘  └──────────┘  └────────────┘  └───────────┘ │
│                        │ Axios                              │
└────────────────────────┼────────────────────────────────────┘
                         │ REST API (JWT Bearer)
┌────────────────────────┼────────────────────────────────────┐
│                   BACKEND (FastAPI + Uvicorn)                │
│                        │                                    │
│  ┌─────────────────────▼──────────────────────────────────┐ │
│  │               Auth Middleware (JWT)                    │ │
│  └────────────────────────────────────────────────────────┘ │
│                        │                                    │
│  ┌─────────────────────▼──────────────────────────────────┐ │
│  │              AI Intent Detector                        │ │
│  │   (LLM → GPT-4o-mini  |  Fallback → Regex Rules)      │ │
│  └────────────────────────────────────────────────────────┘ │
│                        │                                    │
│  ┌─────────────────────▼──────────────────────────────────┐ │
│  │              Domain Router (Dispatch Table)            │ │
│  │  membership | class | revenue | inventory | employee   │ │
│  │  health | dynamic                                     │ │
│  └────────────────────────────────────────────────────────┘ │
│                        │                                    │
│  ┌─────────────────────▼──────────────────────────────────┐ │
│  │        Core Services (Validation, Schema, Audit)       │ │
│  └────────────────────────────────────────────────────────┘ │
│                        │                                    │
│  ┌─────────────────────▼──────────────────────────────────┐ │
│  │           MySQL Database (152 Tables)                  │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

**Request Flow:**
```
User Message → Auth Middleware → Intent Detector → Domain Router → Service Layer → Validator → Database
```

---

## Tech Stack

### Backend
| Technology | Purpose |
|---|---|
| **Python 3.11+** | Runtime |
| **FastAPI 0.115** | Web framework with OpenAPI docs |
| **Uvicorn** | ASGI server |
| **SQLAlchemy 2.0** | ORM & raw SQL via `text()` |
| **PyMySQL** | MySQL database driver |
| **LangChain + OpenAI** | LLM-based intent classification |
| **python-jose** | JWT token encoding/decoding |
| **Passlib + bcrypt** | Password hashing & verification |
| **Pydantic Settings** | Type-safe environment configuration |

### Frontend
| Technology | Purpose |
|---|---|
| **React 19** | UI framework |
| **Vite 8** | Build tool & dev server |
| **React Router 7** | Client-side routing |
| **Axios** | HTTP client |
| **Recharts** | Charts & data visualization |
| **Lucide React** | Icon library |
| **Tailwind CSS 4** | Utility-first styling |

---

## Project Structure

```
cosmic-nadir/
├── backend/
│   ├── main.py                    # FastAPI app entry point & router registration
│   ├── config.py                  # Pydantic-based settings (loaded from .env)
│   ├── database.py                # SQLAlchemy engine, session factory, connection check
│   ├── requirements.txt           # Python dependencies
│   ├── .env.example               # Environment variable template
│   │
│   ├── auth/                      # Authentication module
│   │   ├── routes.py              #   POST /auth/login, /auth/guest
│   │   ├── service.py             #   User lookup, password verify (bcrypt/MD5/plain)
│   │   ├── jwt_handler.py         #   JWT token create & decode
│   │   └── dependencies.py        #   FastAPI dependency: get_current_user
│   │
│   ├── ai/                        # AI chatbot engine
│   │   ├── routes.py              #   POST /ai/chat, GET /ai/chat/status
│   │   ├── intent_detector.py     #   LLM + rule-based intent classification
│   │   ├── domain_router.py       #   Dispatch table mapping intents → services
│   │   ├── form_schema_builder.py #   Dynamic JSON form schema generation
│   │   ├── response_formatter.py  #   Normalize service output → frontend format
│   │   └── llm_provider.py        #   OpenAI/LangChain LLM factory
│   │
│   ├── core/                      # Shared infrastructure
│   │   ├── schema_loader.py       #   MySQL information_schema introspection (cached)
│   │   ├── validator.py           #   Input validation engine
│   │   ├── role_guard.py          #   RBAC dependency factory (admin/member/guest)
│   │   ├── audit_logger.py        #   Per-request audit trail
│   │   └── transaction_manager.py #   DB transaction helpers
│   │
│   ├── domains/                   # Business domain modules
│   │   ├── membership/            #   Members, plans, registrations, renewals
│   │   ├── class_/                #   Classes, schedules, enrollment
│   │   ├── revenue/               #   Payments, monthly/yearly reports
│   │   ├── inventory/             #   Products, stock, suppliers
│   │   ├── employee/              #   Staff directory, attendance
│   │   ├── health/                #   Body assessments, calories, exercises
│   │   └── dynamic/               #   Universal CRUD engine for all 152 tables
│   │       ├── service.py         #     RBAC-aware dynamic record listing/creation
│   │       ├── queries.py         #     Parameterized SQL query builder
│   │       ├── relations.py       #     Parent-child table registry for cascading inserts
│   │       └── routes.py          #     REST endpoints for dynamic operations
│   │
│   ├── scripts/                   # Utility & maintenance scripts
│   ├── tests/                     # Test suite
│   └── logs/                      # Application & audit logs
│
├── frontend/
│   ├── index.html                 # App shell
│   ├── package.json               # Node dependencies & scripts
│   ├── vite.config.js             # Vite configuration
│   ├── eslint.config.js           # ESLint rules
│   │
│   └── src/
│       ├── main.jsx               # React DOM mount
│       ├── App.jsx                # Root component with routing
│       ├── api.js                 # Axios instance (base URL, JWT interceptor)
│       ├── index.css              # Global styles & design system
│       ├── App.css                # Component-level styles
│       │
│       ├── context/
│       │   └── AuthContext.jsx    # Auth state provider (login, logout, guest)
│       │
│       ├── components/
│       │   ├── DashboardLayout.jsx  # Sidebar + top nav + Outlet wrapper
│       │   └── DynamicForm.jsx      # Schema-driven form renderer
│       │
│       └── pages/
│           ├── LoginPage.jsx      # Email/password + guest login
│           └── ChatPage.jsx       # AI chat interface with tables, charts, forms
│
└── README.md                      # ← You are here
```

---

## Getting Started

### Prerequisites

- **Python** 3.11+ ([python.org](https://www.python.org/downloads/))
- **Node.js** 18+ ([nodejs.org](https://nodejs.org/))
- **MySQL** 8.0+ (running, with a `gym_erp` database created)
- **OpenAI API Key** (optional — the system falls back to rule-based classification)

### Backend Setup

```bash
# 1. Navigate to the backend directory
cd backend

# 2. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
copy .env.example .env        # Windows
# cp .env.example .env        # macOS/Linux

# 5. Edit .env with your database credentials and (optionally) OpenAI key
#    At minimum, set: DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD

# 6. Run the development server
python main.py
```

The backend will start at **http://localhost:8000**.
- Swagger Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health Check: http://localhost:8000/health

### Frontend Setup

```bash
# 1. Navigate to the frontend directory
cd frontend

# 2. Install dependencies
npm install

# 3. Start the dev server
npm run dev
```

The frontend will start at **http://localhost:5173**.

---

## Environment Variables

Create a `backend/.env` file based on `.env.example`:

| Variable | Description | Default |
|---|---|---|
| `DB_HOST` | MySQL hostname | `localhost` |
| `DB_PORT` | MySQL port | `3306` |
| `DB_NAME` | Database name | `gym_erp` |
| `DB_USER` | Database username | `root` |
| `DB_PASSWORD` | Database password | *(required)* |
| `SECRET_KEY` | JWT signing secret | `change-me-in-production` |
| `ALGORITHM` | JWT algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token TTL | `60` |
| `OPENAI_API_KEY` | OpenAI API key (optional) | *(empty = rule-based fallback)* |
| `OPENAI_MODEL` | GPT model to use | `gpt-4o-mini` |
| `AUTH_TABLE` | Primary auth table | `employee_master` |
| `AUTH_USERNAME_COLUMN` | Login column | `email` |
| `AUTH_PASSWORD_COLUMN` | Password column | `password` |
| `AUTH_ROLE_COLUMN` | Role/permission column | `permission` |
| `APP_ENV` | Environment name | `development` |
| `APP_HOST` | Server bind address | `0.0.0.0` |
| `APP_PORT` | Server port | `8000` |
| `ALLOWED_ORIGINS` | CORS origins (comma-separated) | `http://localhost:5173,http://localhost:3000` |

---

## API Reference

### System
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Health check + DB connection status |

### Authentication
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/auth/login` | Login with email & password → JWT token |
| `POST` | `/auth/guest` | Guest login → read-only JWT token |

### AI Assistant
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/ai/chat` | Send a natural language message → structured response |
| `GET` | `/ai/chat/status` | Check LLM availability and active mode |

### Membership
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/membership/members` | List members (paginated) |
| `POST` | `/membership/members` | Create a new member |
| `GET` | `/membership/plans` | List all membership plans |
| `POST` | `/membership/register` | Register a membership |
| `PUT` | `/membership/members/{id}/renew` | Renew a membership |

### Classes
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/classes/` | List classes |
| `POST` | `/classes/` | Create a class |
| `POST` | `/classes/{class_id}/register/{user_id}` | Enroll member in class |

### Revenue
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/revenue/monthly?year=&month=` | Monthly revenue summary |
| `GET` | `/revenue/yearly?year=` | Yearly revenue chart data |
| `GET` | `/revenue/payments` | Payment history |

### Inventory
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/inventory/` | List inventory items |
| `POST` | `/inventory/` | Add an inventory item |

### Employees
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/employees/` | List employees |
| `GET` | `/employees/{id}/attendance` | Get employee attendance |

### Health
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health-domain/assessments` | Body assessments |
| `POST` | `/health-domain/assessments` | Record a new assessment |
| `POST` | `/health-domain/workout-log` | Log a workout |

### Dynamic System
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/dynamic/{table_name}` | Query any table (with pagination, search, filters) |
| `POST` | `/dynamic/{table_name}` | Insert into any table (with cascading child inserts) |

> **Note:** All endpoints (except `/auth/login`, `/auth/guest`, and `/health`) require a valid JWT Bearer token.

---

## AI Chatbot

The conversational AI is the primary interface of the application. Users type natural language messages and receive structured responses.

### Intent Detection Pipeline

```
User Message
    │
    ▼
┌──────────────────────┐
│  LLM Classifier      │  ← OpenAI GPT-4o-mini (if OPENAI_API_KEY is set)
│  (high confidence)    │
└──────────┬───────────┘
           │ if unavailable
           ▼
┌──────────────────────┐
│  Rule-Based Engine   │  ← Regex pattern matching (always available)
│  (keyword fallback)  │
└──────────┬───────────┘
           │
           ▼
   Structured Intent
   {intent, domain, action, params, confidence}
```

### Supported Intent Types

| Intent | Description |
|---|---|
| `query_data` | Read data from the database (tables, records, stats) |
| `write_data` | Create or update records (triggers form generation) |
| `generate_report` | Generate aggregated reports (revenue, charts) |
| `unknown` | Unrecognized intent → helpful error message |

### Response Types

| Type | Rendering |
|---|---|
| `table` | Paginated data table with column headers |
| `chart` | Interactive bar/line chart (via Recharts) |
| `summary` | Key-value stat cards |
| `form` | Auto-generated input form from DB schema introspection |
| `text` | Plain text response |
| `error` | Error message |
| `guest_blocked` | Sign-in prompt for write operations in guest mode |

### Smart Parameters

The AI automatically extracts these parameters from natural language:

- **`fetch_all: true`** — When user says "all members", "list all", pagination is disabled
- **`all_columns: true`** — When user requests "full data" or "all columns"
- **`filters: {id: 8}`** — When user specifies a specific ID or email
- **`table_name`** — For dynamic queries against any of the 152 tables

---

## Authentication & RBAC

### Three-Tier Role System

| Role | Access Level |
|---|---|
| **Admin** | Full read/write access to all domains and tables |
| **Member** | Read own data, write to personal records, restricted from management tables |
| **Guest** | Read-only access to public data, write operations return sign-in prompts |

### Auth Flow

1. **Login** → `POST /auth/login` with `{email, password}`
2. Backend checks `employee_master` (primary) → then `user_master` (secondary)
3. Password verified against bcrypt hash, MD5 hash, or plaintext (legacy support)
4. JWT token issued with: `user_id`, `username`, `role`, `user_type`
5. All subsequent requests include `Authorization: Bearer <token>` header

### Data Isolation

- Member-role users are automatically filtered to only see their own records
- The system detects user-linking columns (`user_id`, `member_id`, `mid`) and injects isolation filters
- Restricted tables (e.g., `employee_master`, `audit_log`, `pos_master`) are blocked entirely for members

---

## Dynamic CRUD Engine

The dynamic system enables universal data operations across **all 152 tables** without writing per-table code.

### How It Works

1. **Schema Introspection** — `core/schema_loader.py` reads `information_schema.COLUMNS` to discover table structures at runtime (cached for 5 minutes)
2. **Dynamic Form Generation** — `ai/form_schema_builder.py` converts column metadata into JSON form schemas that the frontend renders
3. **Cascading Relational Inserts** — `domains/dynamic/relations.py` defines parent-child table relationships. When inserting a parent record, child records are automatically created with correct foreign keys
4. **Validation** — `core/validator.py` validates all data against the introspected schema before insertion
5. **RBAC Enforcement** — Every dynamic query is filtered by user role and ownership

### Example: Dynamic Query via Chat

```
User: "Show all data for expert_diet_plan_list"

→ Intent: {domain: "dynamic", action: "dynamic_query", params: {table_name: "expert_diet_plan_list", fetch_all: true}}
→ Schema Loader: introspects columns from information_schema
→ Validator: verifies RBAC permissions
→ Query Builder: generates parameterized SELECT
→ Response: {type: "table", data: [...], columns: [...]}
```

---

## Database Schema

The application works with a **152-table MySQL database** (`gym_erp`). Key tables include:

| Domain | Key Tables |
|---|---|
| **Users** | `user_master`, `employee_master` |
| **Membership** | `membership_master`, `membership_registration` |
| **Classes** | `class_master`, `membership_class_register_master` |
| **Revenue** | `pos_master`, `pos_payment`, `revenue_master` |
| **Inventory** | `inventory`, `product_brand`, `product_category` |
| **Health** | `body_assessment`, `daily_calorie_burn`, `exercise_programme_master` |
| **Nutrition** | `expert_diet_plan_list`, `expert_diet_plan_details` |
| **System** | `audit_log`, `api_keys`, `gym_info`, `settings` |

The full schema dump is available at `backend/schema_dump.txt`.

---

## Testing

```bash
cd backend

# Run all tests
python -m pytest

# Run specific test files
python -m pytest test_chat.py
python -m pytest test_all_features.py

# Run with verbose output
python -m pytest -v

# Test NLP intent detection
python test_nlp.py

# Verify AI data retrieval
python verify_ai_data.py

# Verify RBAC enforcement
python verify_rbac.py
```

---

## Deployment

### Production Checklist

- [ ] Set `APP_ENV=production` in `.env` (disables Swagger docs & SQL echo)
- [ ] Generate a strong `SECRET_KEY` (e.g., `openssl rand -hex 32`)
- [ ] Use a proper MySQL user (not `root`) with least-privilege permissions
- [ ] Set `ALLOWED_ORIGINS` to your actual frontend domain
- [ ] Run behind a reverse proxy (Nginx/Caddy) with HTTPS
- [ ] Build the frontend: `cd frontend && npm run build`
- [ ] Serve the frontend `dist/` folder via the reverse proxy

### Production Backend

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Production Frontend

```bash
cd frontend
npm run build
# Serve dist/ with your reverse proxy
```

---

## License

This project is for internal/educational use. Contact the repository owner for licensing terms.
