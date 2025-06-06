from typing import Dict, List, Optional, Any, TypedDict, Literal
from dataclasses import dataclass
import random
from enum import Enum, auto
from llm_integration import get_llm_client, ModelConfig
from prompts import SYSTEM_PROMPT, create_user_prompt
from events import (
    EventDispatcher, Event, RoundStartEvent, ActionChosenEvent,
    KarmaUpdatedEvent, InventoryUpdatedEvent
)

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
    def __init__(self, dispatcher: EventDispatcher):
        self.dispatcher = dispatcher
        self.resource_zones: Dict[str, ResourceZone] = {
            'ZoneAlpha': ResourceZone('A', 100, 100, 10),
            'ZoneBeta': ResourceZone('B', 100, 100, 10)
        }
        
        # Subscribe to events
        self.dispatcher.subscribe(ActionChosenEvent, self.handle_action_chosen)
    
    async def handle_action_chosen(self, event: ActionChosenEvent) -> None:
        """Handle an action chosen event."""
        if event.action['action_type'] == ActionType.COLLECT:
            details = event.action['details']
            zone = self.resource_zones[details['zone']]
            amount = self.collect_resource(
                event.agent_id,
                details['zone'],
                details['amount'],
                1.0  # Efficiency will be handled by the agent
            )
            # Post inventory update event
            await self.dispatcher.post(InventoryUpdatedEvent(
                agent_id=event.agent_id,
                inventory={zone.resource_type: amount}
            ))
    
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
    def __init__(self, agent_id: str, agent_type: int, model_id: str, model_config: ModelConfig, dispatcher: EventDispatcher):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.dispatcher = dispatcher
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
        
        # Subscribe to events
        self.dispatcher.subscribe(RoundStartEvent, self.handle_round_start)
        self.dispatcher.subscribe(KarmaUpdatedEvent, self.handle_karma_updated)
        self.dispatcher.subscribe(InventoryUpdatedEvent, self.handle_inventory_updated)
    
    async def handle_round_start(self, event: RoundStartEvent) -> None:
        """Handle the start of a new round."""
        if self.current_action_points <= 0:
            return
        
        # Get environment state and other agents' info
        visible_environment_state = {
            'resource_zones': {
                'ZoneAlpha': {'resource_type': 'A', 'current_stock': 100},  # These values should come from the simulation
                'ZoneBeta': {'resource_type': 'B', 'current_stock': 100}
            },
            'current_round': event.round_number
        }
        
        other_agents_public_info: List[Dict[str, Any]] = []  # This will be populated by the simulation
        
        # Choose and post action
        action = await self.choose_action(visible_environment_state, other_agents_public_info)
        await self.dispatcher.post(ActionChosenEvent(
            agent_id=self.agent_id,
            action=action,
            reasoning="Action chosen based on current state"  # This should come from the LLM
        ))
    
    async def handle_karma_updated(self, event: KarmaUpdatedEvent) -> None:
        """Handle karma updates."""
        if event.agent_id == self.agent_id:
            self.karma_vector = event.karma_vector
            self.apply_karmic_restrictions()
    
    async def handle_inventory_updated(self, event: InventoryUpdatedEvent) -> None:
        """Handle inventory updates."""
        if event.agent_id == self.agent_id:
            for resource_type, amount in event.inventory.items():
                self.inventory[resource_type] += amount
    
    async def choose_action(self, visible_environment_state: Dict[str, Any], 
                     other_agents_public_info: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Choose an action using the LLM client."""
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
    
    def apply_karmic_restrictions(self) -> None:
        """Apply restrictions based on karma values."""
        if self.karma_vector['fairness_in_trade'] < -10:
            self.active_restrictions['trade_tool_disabled'] = True
        if self.karma_vector['effort_in_collection'] < -5:
            self.active_restrictions['collection_handicapped'] = True

class Oracle:
    def __init__(self, dispatcher: EventDispatcher):
        self.dispatcher = dispatcher
        self.karmic_ledger: Dict[str, Dict[str, int]] = {}
        
        # Subscribe to events
        self.dispatcher.subscribe(ActionChosenEvent, self.handle_action_chosen)
    
    def register_agent(self, agent: Agent) -> None:
        """Register an agent in the karmic ledger."""
        self.karmic_ledger[agent.agent_id] = agent.karma_vector.copy()
    
    async def handle_action_chosen(self, event: ActionChosenEvent) -> None:
        """Handle an action chosen event and update karma."""
        if event.action['action_type'] == ActionType.COLLECT:
            karma_change = {'effort_in_collection': 1}
        elif event.action['action_type'] == ActionType.PRODUCE_WIDGET:
            karma_change = {'willingness_to_share_surplus': 1}
        else:
            karma_change = {}
        
        if karma_change:
            # Update the ledger
            if event.agent_id not in self.karmic_ledger:
                self.karmic_ledger[event.agent_id] = {}
            
            for component, change in karma_change.items():
                self.karmic_ledger[event.agent_id][component] = \
                    self.karmic_ledger[event.agent_id].get(component, 0) + change
            
            # Post karma update event
            await self.dispatcher.post(KarmaUpdatedEvent(
                agent_id=event.agent_id,
                karma_vector=self.karmic_ledger[event.agent_id].copy()
            ))
    
    def get_public_karma_info(self, agent_id: str) -> Dict[str, int]:
        """Get public karma information for an agent."""
        return self.karmic_ledger.get(agent_id, {}).copy()

class Simulation:
    def __init__(self, num_agents_type1: int, num_agents_type2: int, model_dict: Dict[str, ModelConfig]):
        self.dispatcher = EventDispatcher()
        self.environment = Environment(self.dispatcher)
        self.oracle = Oracle(self.dispatcher)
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
            agent = Agent(f"Agent_1_{i+1}", 1, model_id, model_config, self.dispatcher)
            self.agents.append(agent)
            self.oracle.register_agent(agent)
        
        # Create Type 2 agents
        for i in range(num_agents_type2):
            model_id = model_ids[(num_agents_type1 + i) % len(model_ids)]
            model_config = self.model_dict[model_id]
            agent = Agent(f"Agent_2_{i+1}", 2, model_id, model_config, self.dispatcher)
            self.agents.append(agent)
            self.oracle.register_agent(agent)
    
    async def run_round(self) -> None:
        """Run a single round of the simulation."""
        self.current_round += 1
        print(f"\n--- Starting Round {self.current_round} ---")
        
        # Replenish resources
        self.environment.replenish_resources()
        
        # Post round start event
        await self.dispatcher.post(RoundStartEvent(round_number=self.current_round))
        
        print(f"--- Finished Round {self.current_round} ---")
        self.print_round_summary()
    
    async def run_simulation(self, num_rounds: int) -> None:
        """Run the simulation for a specified number of rounds."""
        for _ in range(num_rounds):
            await self.run_round()
    
    def print_round_summary(self) -> None:
        """Print a summary of the current round."""
        print("\nRound Summary:")
        print("Agent States:")
        for agent in self.agents:
            print(f"{agent.agent_id}:")
            print(f"  Inventory: {agent.inventory}")
            print(f"  Karma: {agent.karma_vector}")
            print(f"  Restrictions: {agent.active_restrictions}")
        
        print("\nEnvironment State:")
        for zone_name, zone in self.environment.resource_zones.items():
            print(f"{zone_name}: {zone.current_stock}/{zone.max_stock} {zone.resource_type}") 