import os
import json
from abc import ABC, abstractmethod
from typing import Dict, Any, TypedDict, Literal
from dotenv import load_dotenv
from google import genai
from openai import AsyncOpenAI

# Load environment variables
load_dotenv()

# Global flag for test mode
USE_TEST_MODE = False

class ModelConfig(TypedDict):
    name: str  # Alias for the model
    source: Literal["google", "openrouter"]

class LLMClient(ABC):
    @abstractmethod
    async def generate_action(self, prompt_text: str) -> Dict[str, Any]:
        """Generate an action based on the prompt text."""
        pass

class TestClient(LLMClient):
    def __init__(self, model_id: str, model_config: ModelConfig):
        self.model_id = model_id  # The actual model identifier
        self.model_config = model_config

    async def generate_action(self, prompt_text: str) -> Dict[str, Any]:
        print("\n" + "="*80)
        print(f"TEST MODE - Model ID: {self.model_id}")
        print(f"Model Alias: {self.model_config['name']}")
        print(f"Source: {self.model_config['source']}")
        print("="*80)
        print("Full Prompt:")
        print("-"*80)
        print(prompt_text)
        print("-"*80 + "\n")
        
        # Return a default action for testing
        return {
            "action_type": "PASS",
            "details": {}
        }

class GoogleClient(LLMClient):
    def __init__(self, model_id: str, model_config: ModelConfig):
        self.model_id = model_id  # The actual model identifier
        self.model_config = model_config
        self.client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

    async def generate_action(self, prompt_text: str) -> Dict[str, Any]:
        try:
            response = self.client.models.generate_content(
                model=self.model_id,  # Use the actual model identifier
                contents=prompt_text
            )
            
            if response.text is None:
                raise ValueError("No response text from Gemini model.")
            
            return json.loads(response.text)
        except Exception as e:
            print(f"Error in GoogleClient: {str(e)}")
            return {
                "action_type": "PASS",
                "details": {}
            }

class OpenRouterClient(LLMClient):
    def __init__(self, model_id: str, model_config: ModelConfig):
        self.model_id = model_id  # The actual model identifier
        self.model_config = model_config
        self.client = AsyncOpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=os.getenv("OPENROUTER_API_KEY")
        )

    async def generate_action(self, prompt_text: str) -> Dict[str, Any]:
        try:
            response = await self.client.chat.completions.create(
                model=self.model_id,  # Use the actual model identifier
                messages=[
                    {"role": "system", "content": "You are a strategic agent in a resource management simulation."},
                    {"role": "user", "content": prompt_text}
                ]
            )
            
            if response.choices[0].message.content is None:
                raise ValueError(f"No response text from {self.model_id} via OpenRouter.")
            
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            print(f"Error in OpenRouterClient: {str(e)}")
            return {
                "action_type": "PASS",
                "details": {}
            }

def get_llm_client(model_id: str, model_config: ModelConfig) -> LLMClient:
    """
    Factory function to create the appropriate LLM client based on the model configuration.
    
    Args:
        model_id: The actual model identifier used to call the model
        model_config: Dictionary containing model alias and source
    
    Returns:
        An instance of either GoogleClient, OpenRouterClient, or TestClient
    """
    if USE_TEST_MODE:
        return TestClient(model_id, model_config)
    elif model_config["source"] == "google":
        return GoogleClient(model_id, model_config)
    else:
        return OpenRouterClient(model_id, model_config) 