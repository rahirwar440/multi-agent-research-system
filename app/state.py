"""
This is the SHARED MEMORY that flows through the entire agent graph.
Every agent reads from this state and writes back to it.
Think of it as a shared whiteboard that all agents can see and update.
"""
from typing import TypedDict, List, Optional


class AgentState(TypedDict):
    # The original user request
    topic: str

    # Filled by Researcher Agent
    research_data: Optional[str]
    sources: Optional[List[str]]

    # Filled by Analyst Agent
    analysis: Optional[str]

    # Filled by Writer Agent
    draft: Optional[str]

    # Filled by Validator Agent
    validation_feedback: Optional[str]
    is_approved: Optional[bool]

    # Retry control (prevents infinite loops)
    revision_count: int

    # Final output
    final_report: Optional[str]

    # For live status updates in UI (streaming)
    current_agent: Optional[str]
    log: List[str]
