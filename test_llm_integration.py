import unittest
import time
from typing import Dict, cast
from llm_integration import (
    LLMClient,
    ModelConfig,
    get_llm_client,
    TestClient,
    GoogleClient,
    OpenRouterClient
)

# Import the model dictionary from run.py
from run import MODEL_DICT

class TestLLMIntegration(unittest.TestCase):
    def setUp(self):
        """Set up test cases with a simple test prompt."""
        self.test_prompt = """
        You are a test agent. Please respond with a simple JSON object in the following format:
        {
            "action_type": "TEST",
            "details": {
                "test_value": "success"
            }
        }
        
        IMPORTANT: Your response must be valid JSON and must include the exact fields shown above.
        """

    def measure_response_time(self, client: LLMClient, prompt: str) -> float:
        """Helper function to measure response time for a client."""
        start_time = time.time()
        response = client.generate_action(prompt)
        end_time = time.time()
        return end_time - start_time

    def test_test_client(self):
        """Test the TestClient implementation."""
        model_id = "test-model"
        model_config: ModelConfig = {
            "name": "test",
            "source": "google"
        }
        client = TestClient(model_id, model_config)
        
        response = client.generate_action(self.test_prompt)
        self.assertIsInstance(response, dict)
        self.assertEqual(response["action_type"], "PASS")

    def test_google_client(self):
        """Test the GoogleClient with Gemini model."""
        # Test Gemini model
        model_id = "gemini-2.5-flash-preview-05-20"
        model_config = MODEL_DICT[model_id]
        client = get_llm_client(model_id, model_config)
        
        # Measure response time
        response_time = self.measure_response_time(client, self.test_prompt)
        print(f"\nGemini response time: {response_time:.2f} seconds")
        
        # Verify response structure
        response = client.generate_action(self.test_prompt)
        self.assertIsInstance(response, dict)
        self.assertIn("action_type", response)
        self.assertIn("details", response)

    def test_openrouter_clients(self):
        """Test all OpenRouter models."""
        openrouter_models = {
            model_id: cast(ModelConfig, config)
            for model_id, config in MODEL_DICT.items() 
            if config["source"] == "openrouter"
        }
        
        for model_id, model_config in openrouter_models.items():
            print(f"\nTesting OpenRouter model: {model_config['name']}")
            client = get_llm_client(model_id, model_config)
            
            # Measure response time
            response_time = self.measure_response_time(client, self.test_prompt)
            print(f"Response time: {response_time:.2f} seconds")
            
            # Verify response structure
            response = client.generate_action(self.test_prompt)
            self.assertIsInstance(response, dict)
            self.assertIn("action_type", response)
            self.assertIn("details", response)

    def test_error_handling(self):
        """Test error handling with invalid prompts."""
        # Test with an invalid JSON response prompt
        invalid_prompt = "Please respond with invalid JSON"
        
        # Test each client type
        for model_id, model_config in MODEL_DICT.items():
            client = get_llm_client(model_id, cast(ModelConfig, model_config))
            response = client.generate_action(invalid_prompt)
            
            # Should return a safe default response
            self.assertIsInstance(response, dict)
            self.assertIn("action_type", response)
            self.assertIn("details", response)
            self.assertEqual(response["action_type"], "PASS")

if __name__ == '__main__':
    unittest.main(verbosity=2) 