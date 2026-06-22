from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.plc import MachineState
from app.utils.timezone import utc_now

MACHINE_STATE_ID = 1


# Load or create the singleton machine_state row.
def get_or_create_machine_state(db: Session) -> MachineState:
    """Get or create machine state."""
    machine_state = db.get(MachineState, MACHINE_STATE_ID)

    if machine_state is not None:
        return machine_state

    machine_state = MachineState(
        id=MACHINE_STATE_ID,
        is_running=False,
        active_batch_id=None,
        active_process_batch_id=None,
    )

    db.add(machine_state)
    db.flush()

    return machine_state


# Update machine running flag and active batch id.
def set_machine_running(
    db: Session,
    *,
    running: bool,
    active_batch_id: int | None = None,
) -> MachineState:
    """Set machine running."""
    machine_state = get_or_create_machine_state(db)

    machine_state.is_running = bool(running)
    machine_state.updated_at = utc_now()
    machine_state.active_batch_id = active_batch_id if running else None

    return machine_state