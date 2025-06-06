from simulation import Simulation

# Create a simulation with 2 agents of each type
sim = Simulation(num_agents_type1=2, num_agents_type2=2)

# Run the simulation for 10 rounds
sim.run_simulation(num_rounds=10)

# Print the final summary
sim.print_simulation_summary()