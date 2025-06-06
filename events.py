import asyncio
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List

# --- Event Structures ---
@dataclass
class Event:
    """Base class for all events."""
    pass

@dataclass
class RoundStartEvent(Event):
    round_number: int

@dataclass
class ActionChosenEvent(Event):
    agent_id: str
    action: Dict[str, Any]
    reasoning: str

@dataclass
class KarmaUpdatedEvent(Event):
    agent_id: str
    karma_vector: Dict[str, int]

@dataclass
class InventoryUpdatedEvent(Event):
    agent_id: str
    inventory: Dict[str, int]

# --- Event Dispatcher ---
class EventDispatcher:
    def __init__(self):
        self.listeners: Dict[type, List[Callable]] = {}

    def subscribe(self, event_type: type, handler: Callable):
        """Subscribe a handler to an event type."""
        if event_type not in self.listeners:
            self.listeners[event_type] = []
        self.listeners[event_type].append(handler)

    async def post(self, event: Event):
        """Post an event to all registered listeners."""
        if type(event) in self.listeners:
            tasks = [
                handler(event)
                for handler in self.listeners[type(event)]
            ]
            await asyncio.gather(*tasks) 