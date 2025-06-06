import asyncio
from simulation import Simulation
from llm_integration import ModelConfig
from typing import Dict

# Dictionary of models with their metadata
MODEL_DICT: Dict[str, ModelConfig] = {
    "gemini-2.5-flash-preview-05-20": {
        "name": "gemini-flash",
        "source": "google"
    },
    "deepseek/deepseek-chat-v3-0324:free": {
        "name": "deepseek-v3",
        "source": "openrouter"
    },
    "deepseek/deepseek-r1-0528:free": {
        "name": "deepseek-r1",
        "source": "openrouter"
    },
    "mistralai/devstral-small:free": {
        "name": "mistral-small",
        "source": "openrouter"
    },
    "qwen/qwen3-32b:free": {
        "name": "qwen-32b",
        "source": "openrouter"
    },
    "meta-llama/llama-4-maverick:free": {
        "name": "llama-4",
        "source": "openrouter"
    }
}

async def main():
    # Create simulation with 3 agents of each type
    sim = Simulation(num_agents_type1=3, num_agents_type2=3, model_dict=MODEL_DICT)
    
    # Run 4 rounds
    await sim.run_simulation(num_rounds=4)
    
    # Print final summary
    sim.print_simulation_summary()

if __name__ == "__main__":
    asyncio.run(main())