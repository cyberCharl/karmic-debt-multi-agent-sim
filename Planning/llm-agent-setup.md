You are an expert Python developer specializing in multi-agent systems and LLM integration. Your task is to refactor the existing simulation code (which has `Agent`, `Oracle`, `Environment`, and `Simulation` classes) to replace the heuristic agent logic with actual LLM-based agents.

The system must support multiple LLM providers (Google and OpenRouter) and manage API keys securely.

**Here is the step-by-step plan:**

**1. Setup and Dependencies:**
First, ensure the necessary libraries are imported and environment variables are loaded.
*   Create a file named `llm_integration.py`.
*   This file will need to import `os`, `json`, `google.generativeai`, `openai`, and `dotenv`.
*   Load environment variables from a `.env` file which contains:
    ```
    GOOGLE_API_KEY="your_google_api_key"
    OPENROUTER_API_KEY="your_openrouter_api_key"
    ```

**2. Create a Unified LLM Client Factory:**
To handle different models and APIs cleanly, create a factory function that returns a client object with a consistent interface.

*   Define a base class `LLMClient` with an abstract method `generate_action(self, prompt_text)`.
*   Create concrete implementations: `GoogleClient` and `OpenRouterClient`, both inheriting from `LLMClient`.
*   The `OpenRouterClient` should use the `openai` library, configured with the `base_url="https://openrouter.ai/api/v1"` and the `OPENROUTER_API_KEY`.
*   Create a factory function `get_llm_client(model_name)` that returns an instance of the correct client based on the model name.
    *   If `model_name` starts with "gemini-", it should return a `GoogleClient`.
    *   Otherwise, it should return an `OpenRouterClient`.
*   The `generate_action` method in each client should make the API call and return the LLM's response text. It should handle basic API errors gracefully (e.g., return an error message string).

**3. Design the LLM Prompts:**
Create a new file `prompts.py` to store the prompt templates. This is the most critical part.

*   **System Prompt (`SYSTEM_PROMPT`):** This defines the agent's persona, goals, and the rules of the game.
    ```python
    SYSTEM_PROMPT = """
    You are a strategic agent in a resource management simulation.
    Your primary goal is to produce as many 'Widgets' as possible.
    Your secondary goal is to maintain a positive Karmic Score, as negative karma can lead to restrictions.

    **Game Rules:**
    - To produce 1 Widget, you need 1 unit of Resource A and 1 unit of Resource B.
    - You have a primary efficiency in collecting one type of resource.
    - You can perform actions like COLLECT, PRODUCE_WIDGET, TRADE_OFFER, or PASS.

    **Your Response MUST be a JSON object with the following structure:**
    {
      "reasoning": "A brief, step-by-step thought process for your decision.",
      "action": {
        "action_type": "COLLECT" | "PRODUCE_WIDGET" | "TRADE_OFFER" | "PASS",
        "details": {
          // For COLLECT: "zone": "ZoneAlpha" or "ZoneBeta"
          // For TRADE_OFFER: "partner_id": "Agent_X", "offer": {"give_A": int, "give_B": int, "request_A": int, "request_B": int}
          // For PRODUCE_WIDGET or PASS: {}
        }
      }
    }

    Analyze your current status, the environment, and other agents' karma to make the most strategic decision.
    """
    ```

*   **User Prompt Template Function (`create_user_prompt`):** This function will dynamically create the prompt with the current state for each agent's turn.
    ```python
    def create_user_prompt(agent_state, environment_state, other_agents_info):
        # This function should format the input dictionaries into a clear, readable string.
        # Example structure:
        return f"""
        **Current State - Round {environment_state['current_round']}**

        **Your Status (Agent {agent_state['agent_id']}):**
        - Inventory: {agent_state['inventory']}
        - Karmic Vector: {agent_state['karma_vector']}
        - Active Restrictions: {agent_state['active_restrictions']}
        - Action Points Remaining: {agent_state['action_points']}

        **Environment State:**
        - Zone Alpha (Resource A): {environment_state['zone_alpha_stock']} available
        - Zone Beta (Resource B): {environment_state['zone_beta_stock']} available

        **Other Agents' Public Info:**
        {other_agents_info_formatted_string} 
        // Format this nicely, e.g., "Agent_2 (Type 2): Karma: {...}"

        Based on all this information, what is your next action? Provide your response in the required JSON format.
        """
    ```

**4. Refactor the `Agent` Class:**
Modify the existing `Agent` class to use the LLM client.

*   In `Agent.__init__`, add a `model_name` parameter. Use the `get_llm_client(model_name)` factory to create and store an `self.llm_client` instance.
*   **Crucially, refactor the `choose_action` method:**
    1.  It should now take the full state information as arguments (`agent_state`, `environment_state`, `other_agents_info`).
    2.  It should call `prompts.create_user_prompt()` to generate the dynamic part of the prompt.
    3.  The full prompt passed to the LLM should be the combination of the system prompt and the user prompt. (Note: For Google's API, the system prompt is a distinct parameter. For OpenAI/OpenRouter, you can prepend it or use the 'system' role in the messages list).
    4.  It should call `self.llm_client.generate_action(full_prompt)`.
    5.  **Implement robust JSON parsing:**
        *   Wrap the `json.loads()` call in a `try-except` block.
        *   If parsing fails or the response is not valid JSON, the agent should default to a safe action, like `{'action_type': 'PASS', 'details': {}}`. Log a warning.
        *   Return the parsed action dictionary.

**5. Update the `Simulation` Class:**
Modify the simulation orchestrator to handle the new agent initialization.

*   In `Simulation.__init__` and/or `setup_simulation`, accept a list of `model_names`.
*   When creating agents, assign a model from this list to each agent (e.g., round-robin `model = model_names[i % len(model_names)]`).
*   The `run_round` loop needs to be updated to gather the necessary state information and pass it to each agent's `choose_action` method.

**Example of Desired Model List:**
```python
# This list will be passed to the Simulation constructor
MODEL_LIST = [
    "gemini-2.5-flash-latest",
    "gemini-2.5-pro-latest",
    "meta-llama/Llama-4-8b-maverick", # Fictional name for Llama 4, adjust if needed
    "deepseek/deepseek-v3-chat", # Fictional name, adjust
    "deepseek/deepseek-r1-chat", # Fictional name, adjust
    "mistralai/devstral-small-2505", # Fictional name, adjust
    "qwen/qwen3-14b-chat" # Fictional name, adjust
]
```

Please generate the code for llm_integration.py, prompts.py, and show the necessary modifications to the Agent and Simulation classes
