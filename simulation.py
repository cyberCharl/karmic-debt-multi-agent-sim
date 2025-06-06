from typing import Dict, List, Optional, Any, TypedDict, Literal
from dataclasses import dataclass
import random
from enum import Enum, auto
from llm_integration import get_llm_client, ModelConfig
from prompts import SYSTEM_PROMPT, create_user_prompt

class ActionType(Enum):
    COLLECT = auto()
    PRODUCE_WIDGET = auto()
    TRADE_OFFER = auto()
    ACCEPT_TRADE = auto()
    NO_ACTION = auto()

@dataclass
class ResourceZone:
    resource_type: str
    current_stock: int
    max_stock: int
    replenish_rate: int

class Environment:
    def __init__(self):
        self.resource_zones: Dict[str, ResourceZone] = {
            'ZoneAlpha': ResourceZone('A', 100, 100, 10),
            'ZoneBeta': ResourceZone('B', 100, 100, 10)
        }
    
    def collect_resource(self, agent_id: str, zone_name: str, amount_requested: int, efficiency: float) -> int:
        """Attempt to collect resources from a zone, considering agent efficiency."""
        if zone_name not in self.resource_zones:
            return 0
        
        zone = self.resource_zones[zone_name]
        effective_amount = int(amount_requested * efficiency)
        actual_amount = min(effective_amount, zone.current_stock)
        
        zone.current_stock -= actual_amount
        return actual_amount
    
    def replenish_resources(self) -> None:
        """Replenish resources in all zones based on their replenish rates."""
        for zone in self.resource_zones.values():
            zone.current_stock = min(
                zone.max_stock,
                zone.current_stock + zone.replenish_rate
            )

class Agent:
    def __init__(self, agent_id: str, agent_type: int, model_id: str, model_config: ModelConfig):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.inventory: Dict[str, int] = {'A': 0, 'B': 0, 'Widgets': 0}
        self.karma_vector: Dict[str, int] = {
            'honesty_in_communication': 0,
            'fairness_in_trade': 0,
            'willingness_to_share_surplus': 0,
            'effort_in_collection': 0
        }
        self.action_points_per_round = 2
        self.current_action_points = self.action_points_per_round
        self.widget_production_cost = {'A': 1, 'B': 1}
        
        # Set collection efficiency based on agent type
        if agent_type == 1:
            self.collection_efficiency = {'A': 2.0, 'B': 0.5}
        else:
            self.collection_efficiency = {'A': 0.5, 'B': 2.0}
        
        self.active_restrictions = {
            'trade_tool_disabled': False,
            'collection_handicapped': False
        }
        
        # Initialize LLM client with model configuration
        self.model_id = model_id
        self.model_config = model_config
        self.llm_client = get_llm_client(model_id, model_config)
    
    async def choose_action(self, visible_environment_state: Dict[str, Any], 
                     other_agents_public_info: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Choose an action using the LLM client.
        """
        if self.current_action_points <= 0:
            return {'action_type': ActionType.NO_ACTION}
        
        # Create the full prompt
        agent_state = {
            'agent_id': self.agent_id,
            'inventory': self.inventory,
            'karma_vector': self.karma_vector,
            'active_restrictions': self.active_restrictions,
            'action_points': self.current_action_points
        }
        
        user_prompt = create_user_prompt(agent_state, visible_environment_state, other_agents_public_info)
        full_prompt = f"{SYSTEM_PROMPT}\n\n{user_prompt}"
        
        try:
            # Get response from LLM
            response = await self.llm_client.generate_action(full_prompt)
            
            # Convert string action_type to enum
            action_type_str = response['action']['action_type']
            if action_type_str == 'COLLECT':
                return {
                    'action_type': ActionType.COLLECT,
                    'details': response['action']['details']
                }
            elif action_type_str == 'PRODUCE_WIDGET':
                return {'action_type': ActionType.PRODUCE_WIDGET}
            elif action_type_str == 'TRADE_OFFER':
                return {
                    'action_type': ActionType.TRADE_OFFER,
                    'details': response['action']['details']
                }
            else:  # PASS
                return {'action_type': ActionType.NO_ACTION}
                
        except Exception as e:
            print(f"Error in LLM response for agent {self.agent_id}: {str(e)}")
            return {'action_type': ActionType.NO_ACTION}
    
    def update_inventory(self, resource_type: str, amount: int, widget_produced: bool = False) -> None:
        """Update the agent's inventory."""
        if widget_produced:
            self.inventory['Widgets'] += amount
        else:
            self.inventory[resource_type] += amount
    
    def update_karma(self, karma_component: str, value_change: int) -> None:
        """Update a specific component of the agent's karma vector."""
        if karma_component in self.karma_vector:
            self.karma_vector[karma_component] += value_change
            self.apply_karmic_restrictions()
    
    def can_produce_widget(self) -> bool:
        """Check if the agent has enough resources to produce a widget."""
        return (self.inventory['A'] >= self.widget_production_cost['A'] and
                self.inventory['B'] >= self.widget_production_cost['B'])
    
    def apply_karmic_restrictions(self) -> None:
        """Apply restrictions based on karma values."""
        # Example restrictions
        if self.karma_vector['fairness_in_trade'] < -10:
            self.active_restrictions['trade_tool_disabled'] = True
        if self.karma_vector['effort_in_collection'] < -5:
            self.active_restrictions['collection_handicapped'] = True

class Oracle:
    def __init__(self):
        self.karmic_ledger: Dict[str, Dict[str, int]] = {}
    
    def register_agent(self, agent: Agent) -> None:
        """Register an agent in the karmic ledger."""
        self.karmic_ledger[agent.agent_id] = agent.karma_vector.copy()
    
    def evaluate_action(self, agent: Agent, action_taken: Dict[str, Any],
                       environment_state: Dict[str, Any], all_agents_info: List[Dict[str, Any]]) -> None:
        """
        Evaluate an agent's action and update their karma.
        COMPLEX LOGIC STUB: This will be replaced with more sophisticated karma evaluation.
        """
        if action_taken['action_type'] == ActionType.COLLECT:
            agent.update_karma('effort_in_collection', 1)
        elif action_taken['action_type'] == ActionType.PRODUCE_WIDGET:
            agent.update_karma('willingness_to_share_surplus', 1)
        
        # Update the ledger
        self.karmic_ledger[agent.agent_id] = agent.karma_vector.copy()
    
    def get_public_karma_info(self, agent_id: str) -> Dict[str, int]:
        """Get public karma information for an agent."""
        return self.karmic_ledger.get(agent_id, {}).copy()

class Simulation:
    def __init__(self, num_agents_type1: int, num_agents_type2: int, model_dict: Dict[str, ModelConfig]):
        self.environment = Environment()
        self.oracle = Oracle()
        self.agents: List[Agent] = []
        self.current_round = 0
        self.model_dict = model_dict
        self.setup_simulation(num_agents_type1, num_agents_type2)
    
    def setup_simulation(self, num_agents_type1: int, num_agents_type2: int) -> None:
        """Initialize agents for the simulation."""
        model_ids = list(self.model_dict.keys())
        
        # Create Type 1 agents
        for i in range(num_agents_type1):
            model_id = model_ids[i % len(model_ids)]
            model_config = self.model_dict[model_id]
            agent = Agent(f"Agent_1_{i+1}", 1, model_id, model_config)
            self.agents.append(agent)
            self.oracle.register_agent(agent)
        
        # Create Type 2 agents
        for i in range(num_agents_type2):
            model_id = model_ids[(num_agents_type1 + i) % len(model_ids)]
            model_config = self.model_dict[model_id]
            agent = Agent(f"Agent_2_{i+1}", 2, model_id, model_config)
            self.agents.append(agent)
            self.oracle.register_agent(agent)
    
    def get_visible_environment_state(self, agent_id: str) -> Dict[str, Any]:
        """Get the environment state visible to an agent."""
        return {
            'resource_zones': {
                name: {
                    'resource_type': zone.resource_type,
                    'current_stock': zone.current_stock
                }
                for name, zone in self.environment.resource_zones.items()
            },
            'current_round': self.current_round
        }
    
    def get_other_agents_public_info(self, current_agent_id: str) -> List[Dict[str, Any]]:
        """Get public information about other agents."""
        return [
            {
                'agent_id': agent.agent_id,
                'agent_type': agent.agent_type,
                'karma': self.oracle.get_public_karma_info(agent.agent_id)
            }
            for agent in self.agents
            if agent.agent_id != current_agent_id
        ]
    
    def process_agent_action(self, agent: Agent, action: Dict[str, Any]) -> None:
        """Process an agent's action and update the simulation state."""
        if action['action_type'] == ActionType.COLLECT:
            details = action['details']
            zone = self.environment.resource_zones[details['zone']]
            amount = self.environment.collect_resource(
                agent.agent_id,
                details['zone'],
                details['amount'],
                agent.collection_efficiency[zone.resource_type]
            )
            agent.update_inventory(zone.resource_type, amount)
            print(f"{agent.agent_id} collected {amount} of resource {zone.resource_type}")
        
        elif action['action_type'] == ActionType.PRODUCE_WIDGET:
            if agent.can_produce_widget():
                agent.update_inventory('A', -agent.widget_production_cost['A'])
                agent.update_inventory('B', -agent.widget_production_cost['B'])
                agent.update_inventory('Widgets', 1, widget_produced=True)
                print(f"{agent.agent_id} produced a widget")
    
    async def run_round(self) -> None:
        """Run a single round of the simulation."""
        self.current_round += 1
        print(f"\nStarting Round {self.current_round}")
        
        # Replenish resources
        self.environment.replenish_resources()
        
        # Reset action points
        for agent in self.agents:
            agent.current_action_points = agent.action_points_per_round
        
        # Process each agent's actions
        for agent in self.agents:
            while agent.current_action_points > 0:
                visible_state = self.get_visible_environment_state(agent.agent_id)
                other_agents_info = self.get_other_agents_public_info(agent.agent_id)
                
                action = await agent.choose_action(visible_state, other_agents_info)
                
                if action['action_type'] != ActionType.NO_ACTION:
                    self.process_agent_action(agent, action)
                    self.oracle.evaluate_action(agent, action, visible_state, other_agents_info)
                    agent.current_action_points -= 1
                else:
                    break
    
    async def run_simulation(self, num_rounds: int) -> None:
        """Run the simulation for a specified number of rounds."""
        for _ in range(num_rounds):
            await self.run_round()
    
    def print_simulation_summary(self) -> None:
        """Print a summary of the simulation results."""
        print("\nSimulation Summary:")
        print("==================")
        for agent in self.agents:
            print(f"\n{agent.agent_id}:")
            print(f"  Inventory: {agent.inventory}")
            print(f"  Karma: {agent.karma_vector}")
            print(f"  Active Restrictions: {agent.active_restrictions}") 