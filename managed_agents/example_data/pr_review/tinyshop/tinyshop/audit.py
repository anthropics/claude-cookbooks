"""Who changed what, and when. Entries are only ever added."""

from tinyshop.clock import Clock
from tinyshop.store import Store


class AuditLog:
    def __init__(self, store: Store, clock: Clock) -> None:
        self._store = store
        self._clock = clock

    def record(self, actor_id: str, order_id: str, change: str) -> None:
        entry = {
            "at": self._clock.now().isoformat(),
            "actor_id": actor_id,
            "order_id": order_id,
            "change": change,
        }
        self._store.audit.append(entry)

    def entries_for(self, order_id: str) -> list[dict]:
        return [entry for entry in self._store.audit if entry["order_id"] == order_id]
