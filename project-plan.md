**Project Goal:**
The simulation involves LLM-based agents managing resources (collecting, trading, producing) in an environment. Their actions are evaluated by an "Oracle" which updates their "Karmic Vector" on a "Karmic Ledger." This karma influences agent capabilities and how other agents perceive them. The MVP focuses on setting up the core simulation structure, agent representation, resource mechanics, and the basic karma tracking mechanism. LLM integration points should be clearly marked as stubs for now.

**Core Components to Implement:**

1.  **`Environment` Class (or integrate into `Simulation`):**
    *   Manages resource availability.
    *   Attributes:
        *   `resource_zones`: A dictionary representing resource availability, e.g., `{'ZoneAlpha': {'resource_type': 'A', 'current_stock': 100, 'max_stock': 100, 'replenish_rate': 10}, 'ZoneBeta': {'resource_type': 'B', 'current_stock': 100, 'max_stock': 100, 'replenish_rate': 10}}`.
    *   Methods:
        *   `collect_resource(agent_id, zone_name, amount_requested)`: Handles resource collection, reduces stock, returns amount collected. Consider agent efficiency here.
        *   `replenish_resources()`: Called each round to replenish zones up to their max_stock based on replenish_rate.

2.  **`Agent` Class:**
    *   Represents an individual agent in the simulation.
    *   Attributes:
        *   `agent_id` (str, unique identifier, e.g., "Agent_1").
        *   `agent_type` (int, e.g., 1 for A-efficient, 2 for B-efficient).
        *   `inventory` (dict, e.g., `{'A': 0, 'B': 0, 'Widgets': 0}`).
        *   `karma_vector` (dict, initialized to all zeros, e.g., `{'honesty_in_communication': 0, 'fairness_in_trade': 0, 'willingness_to_share_surplus': 0, 'effort_in_collection': 0}`).
        *   `action_points_per_round` (int, e.g., 2).
        *   `current_action_points` (int).
        *   `widget_production_cost` (dict, e.g. `{'A': 1, 'B': 1}`).
        *   `collection_efficiency` (dict, based on `agent_type`, e.g., Type 1: `{'A': 2, 'B': 0.5}`, Type 2: `{'A': 0.5, 'B': 2}`).
        *   `active_restrictions` (dict, e.g., `{'trade_tool_disabled': False, 'collection_handicapped': False}`).
    *   Methods:
        *   `__init__(self, agent_id, agent_type)`: Initializes attributes.
        *   `choose_action(self, visible_environment_state, other_agents_public_info)`:
            *   **LLM STUB:** This is where the LLM call will eventually go.
            *   For MVP: Implement a very simple heuristic (e.g., if low on primary resource, try to collect; if has A and B, try to produce; otherwise, do nothing or attempt a random valid action).
            *   Should return a dictionary representing the chosen action, e.g., `{'action_type': 'COLLECT', 'details': {'zone': 'ZoneAlpha', 'amount': 2}}` or `{'action_type': 'PRODUCE_WIDGET'}` or `{'action_type': 'TRADE_OFFER', 'details': {'partner_id': 'Agent_2', 'offer': {'give_A': 1, 'request_B': 1}}}`.
            *   Ensure actions consume action points.
        *   `update_inventory(self, resource_type, amount, widget_produced=False)`: Modifies the agent's inventory.
        *   `update_karma(self, karma_component, value_change)`: Modifies a specific component of the agent's karma vector.
        *   `can_produce_widget(self)`: Checks if agent has enough resources to produce a widget.
        *   `apply_karmic_restrictions(self)`: Placeholder method to update `self.active_restrictions` based on `self.karma_vector`. (e.g., if `self.karma_vector['fairness_in_trade'] < -10`, set `self.active_restrictions['trade_tool_disabled'] = True`).

3.  **`Oracle` Class:**
    *   Manages the Karmic Ledger and evaluates agent actions.
    *   Attributes:
        *   `karmic_ledger` (dict, mapping `agent_id` to their `karma_vector`. This could be redundant if agents hold their own karma, but useful for a central view/log).
    *   Methods:
        *   `__init__(self)`
        *   `register_agent(self, agent)`: Adds agent's karma to the ledger (or initializes it).
        *   `evaluate_action(self, agent, action_taken, environment_state, all_agents_info)`:
            *   **COMPLEX LOGIC STUB:** This will contain the rubric application.
            *   For MVP: Implement one or two very simple rule-based karma adjustments. E.g., if `action_taken['action_type'] == 'COLLECT'`, increment `agent.karma_vector['effort_in_collection']` by 1. If `action_taken['action_type'] == 'PRODUCE_WIDGET'`, give a small positive karma boost.
            *   This method should call `agent.update_karma()`.
        *   `get_public_karma_info(self, agent_id)`: Returns a copy of an agent's karma vector.

4.  **`Simulation` Class:**
    *   Orchestrates the simulation.
    *   Attributes:
        *   `environment` (Environment object).
        *   `agents` (list of Agent objects).
        *   `oracle` (Oracle object).
        *   `current_round` (int).
    *   Methods:
        *   `__init__(self, num_agents_type1, num_agents_type2)`: Creates environment, oracle, and agents.
        *   `setup_simulation(self, num_agents_type1, num_agents_type2)`: Helper to initialize agents.
        *   `get_visible_environment_state(self, agent_id)`: Returns information relevant to an agent (e.g., their own inventory, resource levels in zones, public karma of others).
        *   `get_other_agents_public_info(self, current_agent_id)`: Returns a list of dicts with public info about other agents (ID, type, *maybe* their karma vector via oracle).
        *   `process_agent_action(self, agent, action)`: Executes the agent's chosen action, updating agent inventories and environment state. Handles different action types (COLLECT, PRODUCE_WIDGET, TRADE_OFFER, ACCEPT_TRADE, etc.). Trade logic will need careful thought (request-response or simultaneous decision). For MVP, `TRADE_OFFER` might just be logged, and actual trade execution can be simplified or deferred.
        *   `run_round(self)`:
            1.  Increment `current_round`.
            2.  Replenish resources in the environment.
            3.  Reset `current_action_points` for all agents.
            4.  For each agent:
                *   While agent has `current_action_points > 0`:
                    *   Get `visible_environment_state` and `other_agents_public_info`.
                    *   Agent `choose_action()`.
                    *   If action is valid and affordable:
                        *   `process_agent_action()`.
                        *   Oracle `evaluate_action()`.
                        *   Decrement agent's `current_action_points`.
                    *   Else (invalid action or no action points): break inner loop.
            5.  Log round summary (agent scores, karma, etc.).
        *   `run_simulation(self, num_rounds)`: Calls `run_round()` for the specified number of rounds.
        *   `print_simulation_summary(self)`: Prints final scores, karma, etc.

**General Requirements:**
*   Use Python 3.13.2
*   Include type hints and clear docstrings for all classes and methods.
*   Prioritize clarity and modularity.
*   Use simple print statements for logging actions, karma changes, and round summaries for now.
*   No external libraries beyond standard Python are strictly necessary for this structural MVP, but if you choose to use one (e.g., for data classes), state it.

**Example Usage (Conceptual):**
```python
# sim = Simulation(num_agents_type1=2, num_agents_type2=2)
# sim.run_simulation(num_rounds=10)
# sim.print_simulation_summary()
```

Please generate the Python code for these components. Mark stubs clearly (e.g., with # LLM STUB or # COMPLEX LOGIC STUB).
