import re
from datetime import date, timedelta

def break_down_task(task) -> list[dict]:
    """
    Break a parent task into smaller subtasks.

    V1 uses rule-based splitting on commas and 'and'.

    Args:
        task: Existing Task model instance.

    Returns:
        List of dictionaries containing title and description.
    """

    #Prefer the task description for the detaild breakdown
    source_text = task.description.strip()
    if not source_text:
        source_text = task.title.strip()
    
    #Split using commas or the word 'and'
    parts = re.split(
        r",|\s+and\s+",
        source_text,
        flags=re.IGNORECASE
    )

    subtasks = []

    for part in parts:
        title = part.strip(" .,!?:;-")

        if not title:
            continue
        
        subtasks.append({
            "title" : title,
            "description" : (
                f"Subtask of {task.title}: {title}"
            )
        })
    return subtasks

def parse_task_text(text, today):
    """
    Convert natural-language task descriptions into structured data.

    Args:
        text (str): Natural-language task description.
        today (date): Current date, supplied by the caller.

    Returns:
        dict: Task fields including title, description,
              due_date and optional recurrence.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Task text cannot be empty")
    
    original_text = " ".join(text.strip().split())
    parsed_text = original_text

    due_date = None
    recurrence = None

    #Rule no 1 Dectect Tomorrow
    if re.search(r"\btomorrow\b", parsed_text, re.IGNORECASE):
        due_date = today + timedelta(days=1)
    
    #Rule no 2: Detect 1st of month
    elif re.search(r"\b1st\b", parsed_text, re.IGNORECASE):
        due_date = date(today.year, today.month, 1)

        #Find the next upcoming 1st
        if due_date <= today:
            if today.month == 12:
                due_date = date(today.year + 1,1,1)
            else:
                due_date = date(today.year, today.month + 1, 1)
    
    #Rule 3 Detect monthly reccurence
    if re.search(r"\bevery\s+month\b", parsed_text, re.IGNORECASE):
        recurrence = "monthly"

    #Remove recognized data and recurrence phrases
    parsed_text = re.sub(r"\btomorrow\b","", parsed_text, flags= re.IGNORECASE)
    parsed_text = re.sub(r"\b1st\b","", parsed_text, flags= re.IGNORECASE)
    parsed_text = re.sub(r"\bevery\s+month\b","", parsed_text, flags= re.IGNORECASE)

    #Remove common introductory phrases
    parsed_text = re.sub(
        r"^(remind me to|remind me|create a task to|"
        r"add a task to|create task to|please)\s*",
        "",
        parsed_text,
        flags=re.IGNORECASE
    )

    #Clean title
    title = parsed_text.strip(" .,!?")
    
    if not title:
        raise ValueError("Unable to determibne task title")
    
    result = {
        "title" : title,
        "description": original_text,
        "due_date": due_date
    }

    if recurrence:
        result["recurrence"] = recurrence
    return result