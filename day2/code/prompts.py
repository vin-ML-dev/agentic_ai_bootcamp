"""
Day 2 - Prompt and tool
"""

from langchain_core.tools import tool
from langchain_core.utils.function_calling import convert_to_openai_tool

# Instructions for the model
SYSTEM_PROMPT = (
    "You are a customer support assistant. "
    "Read the ticket and propose a short note to add to it."
)


# A normal Python function -> @tool makes it a tool
#   name        = function name
#   description = first line of the docstring
#   parameters  = function inputs + types + the Args: lines
@tool(parse_docstring=True)
def add_ticket_note(ticket_id: str, note: str) -> str:
    """Add a short note to a support ticket.

    Args:
        ticket_id: Ticket ID, e.g. T-1001
        note: The note to add
    """
    # It would change a record, so today we NEVER run it - we only look at the request
    return f"Note added to {ticket_id}"


# Convert the tool into the format the model understands
ADD_TICKET_NOTE_TOOL = convert_to_openai_tool(add_ticket_note)
