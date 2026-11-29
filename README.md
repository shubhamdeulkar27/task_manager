
## Natural Language Task Creation

### Parser Function

**Location:** `tasks/ai.py`

**Function signature:**

```python
def parse_task_text(text: str, today: date) -> dict:
    """
    Converts natural-language task descriptions into
    structured task data.

    Args:
        text (str): User-provided natural-language task.
        today (date): Current date used for date parsing.

    Returns:
        dict: Dictionary containing:
            - title
            - description
            - due_date
            - recurrence (optional)
    """
```

### Version 1: Rule-based Parser

Currently implemented using Python datetime and
regular expressions.

Supported expressions:
- tomorrow
- 1st
- every month

### Future Implementation: LLM Integration

The parser implementation can later be replaced
with an LLM-based solution without changing the
API endpoint or its expected output structure.

The function must always return the same dictionary
structure.

All parsed output must be validated through
`TaskSerializer` before saving to the database.

### API Endpoint

`POST /api/tasks/from-text/`

Request:

```json
{
    "text": "Remind me to pay electricity bill tomorrow"
}
```
