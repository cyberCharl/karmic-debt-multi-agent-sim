**Project Goal:** Refactor the existing synchronous simulation to be asynchronous using Python's `asyncio` library. The primary objective is to run all agent LLM API calls for a given turn concurrently, drastically reducing the round time from the sum of all API calls to the time of the single longest API call.

**High-Level Plan:**
1.  Convert the I/O-bound LLM client methods in `llm_integration.py` to be `async`.
2.  Update the `Agent.choose_action` method to be `async` and `await` the LLM call.
3.  Modify the `Simulation.run_round` method to be `async` and use `asyncio.gather` to execute all agent actions concurrently.
4.  Update the main entry point in `run.py` to use `asyncio.run()` to start the simulation.

---

### **Step-by-Step Instructions:**

**1. Refactor `llm_integration.py` for Asynchronous I/O:**

*   Modify the `LLMClient` base class to have an `async def generate_action(...)` method signature.
*   In `GoogleClient`, change the client initialization to use the async version: `self.client = google.generativeai.GenerativeModel(...)`. The `generate_content` method is already awaitable, so you will now need to use `await self.client.generate_content(...)`.
*   In `OpenRouterClient`, change the client initialization to use `openai.AsyncOpenAI(...)`.
*   Update the `generate_action` method in both `GoogleClient` and `OpenRouterClient` to be `async def`.
*   Ensure you `await` the respective API calls (`generate_content` for Google, `chat.completions.create` for OpenRouter).

**2. Refactor `agent.py`:**

*   In the `Agent` class, change the `choose_action` method signature to `async def choose_action(...)`.
*   Inside this method, when you call the LLM client, you must now use `await`:
    ```python
    # Before
    # response_text = self.llm_client.generate_action(...)

    # After
    response_text = await self.llm_client.generate_action(...)
    ```

**3. Refactor `simulation.py` (Core Logic Change):**

*   In the `Simulation` class, change the `run_simulation` and `run_round` method signatures to `async def`.
*   The `run_round` method requires the most significant change. Instead of looping through agents and awaiting each one sequentially, you will gather all the tasks and run them concurrently.

    **Modify the agent action loop as follows:**

    ```python
    # --- Inside async def run_round(self): ---

    # ... (replenish resources, reset action points) ...

    # 1. Create a list of coroutine tasks for all agents' actions
    action_tasks = []
    for agent in self.agents:
        # Get the state information for this agent
        visible_state = self.get_visible_environment_state(agent.agent_id)
        other_agents_info = self.get_other_agents_public_info(agent.agent_id)
        
        # Create the task and add it to the list
        task = agent.choose_action(visible_state, other_agents_info)
        action_tasks.append(task)

    # 2. Run all tasks concurrently and gather the results
    # The 'actions' variable will be a list of the action dictionaries returned by each agent
    actions = await asyncio.gather(*action_tasks)

    # 3. Now, process the results sequentially
    for agent, action in zip(self.agents, actions):
        if action and action.get("action_type") != "PASS":
            print(f"Processing action for {agent.agent_id}: {action}")
            self.process_agent_action(agent, action)
            self.oracle.evaluate_action(agent, action) # This can remain synchronous
        # Decrement action points, etc.

    # ... (log round summary) ...
    ```

**4. Refactor `run.py` (Entry Point):**

*   Import the `asyncio` library.
*   The final part of your script that initializes and runs the simulation needs to be wrapped in `asyncio.run()`.

    ```python
    # Before
    # if __name__ == "__main__":
    #     sim = Simulation(...)
    #     sim.run_simulation(num_rounds=10)

    # After
    if __name__ == "__main__":
        sim = Simulation(...)
        asyncio.run(sim.run_simulation(num_rounds=10))
    ```

Please apply these changes across the specified files to enable concurrent agent decision-making.