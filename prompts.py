from typing import Dict, List, Any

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

def format_other_agents_info(other_agents_info: List[Dict[str, Any]]) -> str:
    """Format other agents' information into a readable string."""
    formatted = []
    for agent in other_agents_info:
        agent_str = f"Agent {agent['agent_id']} (Type {agent['agent_type']}):"
        agent_str += f"\n  Karma: {agent['karma']}"
        formatted.append(agent_str)
    return "\n".join(formatted)

def create_user_prompt(agent_state: Dict[str, Any], 
                      environment_state: Dict[str, Any], 
                      other_agents_info: List[Dict[str, Any]]) -> str:
    """Create a user prompt with the current state information."""
    return f"""
**Current State - Round {environment_state['current_round']}**

**Your Status (Agent {agent_state['agent_id']}):**
- Inventory: {agent_state['inventory']}
- Karmic Vector: {agent_state['karma_vector']}
- Active Restrictions: {agent_state['active_restrictions']}
- Action Points Remaining: {agent_state['action_points']}

**Environment State:**
- Zone Alpha (Resource A): {environment_state['resource_zones']['ZoneAlpha']['current_stock']} available
- Zone Beta (Resource B): {environment_state['resource_zones']['ZoneBeta']['current_stock']} available

**Other Agents' Public Info:**
{format_other_agents_info(other_agents_info)}

Based on all this information, what is your next action? Provide your response in the required JSON format.
""" 