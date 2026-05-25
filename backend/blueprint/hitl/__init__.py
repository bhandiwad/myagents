"""Human-in-the-loop checkpoint primitive.

A vertical workflow declares a Checkpoint at each gate. The framework:
1. Writes the evidence + Checkpoint row.
2. Audit-logs `checkpoint.created`.
3. `interrupt()`s the LangGraph workflow.
4. Resumes when the analyst POSTs a decision to /checkpoints/{id}.
5. Audit-logs the decision + actor.
"""

from .models import Checkpoint, CheckpointDecision, CheckpointStatus

__all__ = ["Checkpoint", "CheckpointDecision", "CheckpointStatus"]
