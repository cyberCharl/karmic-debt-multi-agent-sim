**Project Goal:** Refactor the simulation from a tightly-coupled, object-oriented structure to a decoupled, event-driven architecture. This will make the system more modular, extensible, and easier to test. Components will no longer call each other's methods directly; instead, they will publish events and subscribe to the events they care about.

**Architectural Vision:**
1.  We will create a central `EventDispatcher`.
2.  We will define structured `Event` classes using `dataclasses`.
3.  Core components (`Simulation`, `Agent`, `Oracle`, `Environment`) will be refactored into event publishers and subscribers.
4.  The main simulation loop will be simplified to a clock that emits `ROUND_START` events, with all subsequent logic being a chain reaction of events.

---

### **Step-by-Step Instructions:**

**1. Create a New File: `events.py`**

*   This file will define the event bus and the event data structures.
*   Use Python's `dataclasses` for clear, typed event payloads.

    ```python
    # in events.py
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
        karma_vector: Dict[str, float]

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
    ```

**2. Refactor `simulation.py` to be an Event Orchestrator:**

*   The `Simulation` class should be initialized with an `EventDispatcher`.
*   Its `__init__` method is now responsible for creating the components AND wiring them up by subscribing their handlers to the dispatcher.
*   The `run_round` method becomes dramatically simpler. It no longer contains any game logic. It only manages the clock and posts high-level events.

    ```python
    # in Simulation class
    # ...
    async def run_round(self):
        self.current_round += 1
        print(f"\n--- Starting Round {self.current_round} ---")
        
        # Replenish resources (can be a direct call or an event)
        self.environment.replenish_resources()

        # Post the event that triggers all agent actions
        await self.dispatcher.post(RoundStartEvent(round_number=self.current_round))
        
        # (Optional) Post a RoundEnd event if other systems need to do cleanup
        print(f"--- Finished Round {self.current_round} ---")
        self.print_round_summary()
    ```

**3. Refactor `Agent`, `Oracle`, and `Environment` into Listeners/Publishers:**

*   **General Pattern:**
    *   Each class's `__init__` will now accept the `dispatcher` as an argument.
    *   In `__init__`, call `dispatcher.subscribe(...)` to register its handler methods.
    *   Methods that were previously called directly (e.g., `oracle.evaluate_action`) are renamed to be handlers (e.g., `handle_action_chosen`) and now accept an `Event` object as their parameter.
    *   When a component needs to cause a change elsewhere, it calls `await self.dispatcher.post(...)` instead of calling another object's method.

*   **`Agent` Class:**
    *   **Subscribes to:** `RoundStartEvent`. The handler `handle_round_start` will trigger `self.choose_action`.
    *   **Publishes:** `ActionChosenEvent` after the LLM returns an action.
    *   **Subscribes to:** `KarmaUpdatedEvent`, `InventoryUpdatedEvent` to update its internal state.

*   **`Oracle` Class:**
    *   **Subscribes to:** `ActionChosenEvent`. Its handler, `handle_action_chosen`, contains the logic to evaluate the action.
    *   **Publishes:** `KarmaUpdatedEvent` after evaluating the action.

*   **`Environment` Class:**
    *   **Subscribes to:** `ActionChosenEvent`. Its handler will check if `action['action_type'] == 'COLLECT'`.
    *   **Publishes:** `InventoryUpdatedEvent` after an agent successfully collects resources.

**4. Update `run.py` to Wire Everything Up:**

*   The main script will now look like this conceptually:

    ```python
    # in run.py
    # ...
    if __name__ == "__main__":
        dispatcher = EventDispatcher()
        
        # Create components, passing the dispatcher to each
        oracle = Oracle(dispatcher)
        environment = Environment(dispatcher)
        agents = [Agent(..., dispatcher=dispatcher) for ... in ...]

        # The simulation class now takes all components
        sim = Simulation(
            dispatcher=dispatcher,
            agents=agents,
            oracle=oracle,
            environment=environment
        )
        
        # The simulation's __init__ is responsible for the subscriptions
        sim.setup_subscriptions() # A new method to keep __init__ clean
        
        asyncio.run(sim.run_simulation(num_rounds=10))
    ```

Please perform this refactoring. The goal is to completely decouple the core components, using the `EventDispatcher` as the sole means of communication between them.