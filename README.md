# Karmic Ledger in Action: Simulating Accountable Resource Management with LLM Agents

This project implements a multi-agent simulation where agents manage resources while being evaluated by a karmic system. The simulation tracks agent actions and their impact on a karmic ledger, which influences agent capabilities and interactions.

## Features

- Resource management simulation with multiple agent types
- Karmic ledger system tracking agent behavior
- Resource collection and production mechanics
- Agent interaction and trade system
- Action point-based turn system

## Setup

1. Ensure you have Python 3.13.2 or later installed
2. Create a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Unix/macOS
   # or
   .venv\Scripts\activate  # On Windows
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Simulation

```python
from simulation import Simulation

# Create a simulation with 2 agents of each type
sim = Simulation(num_agents_type1=2, num_agents_type2=2)

# Run the simulation for 10 rounds
sim.run_simulation(num_rounds=10)

# Print the final summary
sim.print_simulation_summary()
```

## Project Structure

- `simulation.py`: Main simulation module containing all core classes
- `requirements.txt`: Project dependencies
- `project-plan.md`: Detailed project specifications and implementation plan 