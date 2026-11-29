# Task Manager API

A Django REST Framework API for managing tasks, including CRUD
operations, filtering, search, ordering, pagination, natural-language
task creation, subtasks, task breakdown, and optional idempotency keys.

> Confirm the exact serializer fields, priority choices, authentication
> requirements, and route names against the current project before
> submission. The examples below reflect the implementation discussed
> during development.

## Setup

Commands below use Windows PowerShell and assume you are in the
directory containing `manage.py`.

### 1. Create and activate a virtual environment

``` powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation:

``` powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 2. Install requirements

``` powershell
pip install -r requirements.txt
```

Ensure `requirements.txt` includes Django, Django REST Framework,
`django-filter`, and a PostgreSQL driver such as `psycopg` or
`psycopg2-binary`.

### 3. Start PostgreSQL with Docker

Example `docker-compose.yml` (adjust credentials and database name to
match your Django settings):

``` yaml
services:
  db:
    image: postgres:16
    container_name: task-manager-db
    environment:
      POSTGRES_DB: task_manager
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

Start it:

``` powershell
docker compose up -d
docker compose ps
```

When Django runs on your host machine, the database host is commonly
`127.0.0.1` and the port is `5432`. Make sure the database name,
username, and password match the compose file.

### 4. Configure environment variables

If your Django settings read database configuration from environment
variables, set them in the current PowerShell session. Example:

``` powershell
$env:DB_NAME = "task_manager"
$env:DB_USER = "postgres"
$env:DB_PASSWORD = "postgres"
$env:DB_HOST = "127.0.0.1"
$env:DB_PORT = "5432"
```

If you enable an external LLM provider, set its API key:

``` powershell
$env:LLM_API_KEY = "your-api-key"
```

Read it in Python with `os.environ.get("LLM_API_KEY")`. Do not commit
API keys or `.env` files. Add `.env` to `.gitignore`. If the project
uses only the rule-based parser, an LLM key may not be required.

### 5. Apply migrations and run the server

``` powershell
python manage.py migrate
python manage.py runserver
```

The local server is `http://127.0.0.1:8000/`.

## Overview and features

-   Task create, list, retrieve, update, partial update, and delete.
-   Filter tasks by `completed` and `priority`.
-   Search task `title` and `description`.
-   Order by supported fields such as `created_at`, `updated_at`,
    `due_date`, `title`, and `priority`.
-   Page-number pagination (10 items by default; configurable
    `page_size` if enabled).
-   Create a task from natural-language text.
-   List and create subtasks.
-   Generate subtasks from a task description.
-   Optional idempotency for task creation, natural-language creation,
    and breakdown.

Base API URL: `http://127.0.0.1:8000/api/`.

## Endpoints

Examples use representative values. The exact fields returned depend on
the current `TaskSerializer`.

### Task CRUD

  Method   Endpoint             Description
  -------- -------------------- -----------------------
  GET      `/api/tasks/`        List tasks
  POST     `/api/tasks/`        Create task
  GET      `/api/tasks/{id}/`   Retrieve task
  PUT      `/api/tasks/{id}/`   Replace task
  PATCH    `/api/tasks/{id}/`   Partially update task
  DELETE   `/api/tasks/{id}/`   Delete task

Create request:

``` http
POST /api/tasks/
Content-Type: application/json
Idempotency-Key: task-create-001
```

``` json
{
  "title": "Prepare API documentation",
  "description": "Write README and OpenAPI specification",
  "completed": false,
  "priority": "high"
}
```

Example response (`201 Created`):

``` json
{
  "id": 12,
  "title": "Prepare API documentation",
  "description": "Write README and OpenAPI specification",
  "completed": false,
  "priority": "high"
}
```

Retrieve:

``` http
GET /api/tasks/12/
```

Partial update:

``` http
PATCH /api/tasks/12/
Content-Type: application/json
```

``` json
{
  "completed": true
}
```

Delete:

``` http
DELETE /api/tasks/12/
```

Successful deletion commonly returns `204 No Content`.

### Filtering, search, ordering, and pagination

All options can be combined:

``` http
GET /api/tasks/?completed=true&priority=high&search=rent&ordering=-created_at&page=2
```

  ------------------------------------------------------------------------
  Query parameter         Example                  Meaning
  ----------------------- ------------------------ -----------------------
  `completed`             `completed=true`         Filter completion
                                                   status

  `priority`              `priority=high`          Filter priority

  `search`                `search=rent`            Search title and
                                                   description

  `ordering`              `ordering=-created_at`   Sort; prefix `-` for
                                                   descending

  `page`                  `page=2`                 Page number

  `page_size`             `page_size=10`           Page size, subject to
                                                   configured maximum
  ------------------------------------------------------------------------

Example response:

``` json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 12,
      "title": "Pay rent",
      "description": "Transfer rent to landlord",
      "completed": true,
      "priority": "high"
    }
  ]
}
```

An empty `results` list on page 2 can simply mean there are not enough
matching records for that page.

### Priority route

``` http
GET /api/tasks/priority/high/
```

Returns tasks with the requested priority. Valid values depend on the
choices configured on the model field.

Example response:

``` json
[
  {
    "id": 12,
    "title": "Prepare API documentation",
    "completed": false,
    "priority": "high"
  }
]
```

An invalid priority should return `400 Bad Request` using the standard
error shape.

### Natural-language task creation

``` http
POST /api/tasks/from-text/
Content-Type: application/json
Idempotency-Key: from-text-001
```

Request:

``` json
{
  "text": "Remind me to pay rent tomorrow"
}
```

The parser converts the text into task data. The result is validated
with `TaskSerializer` before saving.

Illustrative response (`201 Created`):

``` json
{
  "id": 13,
  "title": "Pay rent",
  "description": "",
  "completed": false,
  "priority": "medium",
  "due_date": "2026-11-30"
}
```

The actual parsed title, date, defaults, and response fields depend on
the parser and serializer. The current parser is rule-based; if an
external LLM is enabled, configure `LLM_API_KEY`. Missing required LLM
configuration may return `503`; parser/provider errors or unusable
parser output may return `502`, depending on the implemented exception
handling.

### Subtasks

List subtasks:

``` http
GET /api/tasks/12/subtasks/
```

Example response:

``` json
[
  {
    "id": 14,
    "title": "Draft endpoint reference",
    "completed": false,
    "priority": "medium",
    "parent": 12
  }
]
```

Create a subtask:

``` http
POST /api/tasks/12/subtasks/
Content-Type: application/json
```

``` json
{
  "title": "Draft endpoint reference",
  "description": "Document request and response examples",
  "completed": false,
  "priority": "medium"
}
```

Illustrative response (`201 Created`):

``` json
{
  "id": 14,
  "title": "Draft endpoint reference",
  "description": "Document request and response examples",
  "completed": false,
  "priority": "medium",
  "parent": 12
}
```

A subtask cannot have its own subtasks.

### Task breakdown

``` http
POST /api/tasks/12/breakdown/
Idempotency-Key: breakdown-001
```

The rule-based breakdown function generates smaller tasks from the
parent task description. Generated tasks should all be validated before
any are saved, and creation should be wrapped in a database transaction.

Illustrative response (`201 Created`):

``` json
[
  {
    "id": 15,
    "title": "Research endpoint requirements",
    "completed": false,
    "priority": "medium",
    "parent": 12
  },
  {
    "id": 16,
    "title": "Write endpoint examples",
    "completed": false,
    "priority": "medium",
    "parent": 12
  }
]
```

A subtask cannot be broken down recursively.

## Idempotency

The optional `Idempotency-Key` header is supported on:

-   `POST /api/tasks/`
-   `POST /api/tasks/from-text/`
-   `POST /api/tasks/{id}/breakdown/`

Expected behaviour:

-   New key: process request and store a successful response.
-   Same key and same body: replay the stored response without creating
    duplicates (and without invoking the text parser again).
-   Same key and different body: return `422 Unprocessable Entity`.
-   Failed/invalid requests are not stored as successful results.

The assignment implementation uses a module-level in-memory dictionary.
It is cleared on server restart and is not shared between multiple
worker processes. It is not sufficient for production concurrency; use a
shared persistent store and atomic key reservation in production.

## Validation error format

Validation errors use the project's common envelope:

``` json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed.",
    "details": [
      {
        "field": "title",
        "issue": "This field is required."
      }
    ]
  }
}
```

Example invalid create request (missing `title`):

``` http
POST /api/tasks/
Content-Type: application/json
```

``` json
{
  "description": "A task without a title",
  "priority": "urgent"
}
```

Illustrative response (`400 Bad Request`):

``` json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed.",
    "details": [
      {
        "field": "title",
        "issue": "This field is required."
      },
      {
        "field": "priority",
        "issue": "Select a valid choice."
      }
    ]
  }
}
```

Reusing an idempotency key with a different body returns `422`:

``` json
{
  "error": {
    "code": "IDEMPOTENCY_KEY_REUSED",
    "message": "This Idempotency-Key was already used with a different request body.",
    "details": [
      {
        "field": "Idempotency-Key",
        "issue": "Use a new key for a different request body."
      }
    ]
  }
}
```

## What the AI-generated checklist missed and what I changed

The initial AI-generated checklist was a useful starting point, but
implementation exposed edge cases that needed to be made explicit. I
added or clarified:

1.  **Validate before saving:** natural-language parser output and
    generated subtasks are validated through `TaskSerializer`.
2.  **Atomic breakdown:** validate every generated subtask first, then
    save them in a transaction to avoid partial creation.
3.  **Subtask restrictions:** a subtask cannot itself have subtasks or
    be broken down recursively.
4.  **Consistent errors:** failures use a common `error` object
    containing `code`, `message`, and `details`.
5.  **Retry safety:** optional idempotency keys prevent duplicate
    successful creates and prevent the natural-language parser from
    running again on a replay.
6.  **Combined list operations:** filtering, search, ordering, and
    pagination are supported together on the task list endpoint.

Revise this note if your original AI-generated checklist identified
different omissions or you made other changes.

See [`openapi.yaml`](./openapi.yaml) for the hand-written OpenAPI
description.
