from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True, slots=True)
class CommandDescription:
    command_id: int
    client_id: int
    owner_id: int
    description: str
    created_at: datetime
    updated_at: datetime
    id: str | None = None
