"""
Function Calling Implementation Patterns for OpenAI
Registry-based function management with validation and execution
"""

import json
import inspect
import logging
from typing import Dict, Any, Callable, List, Optional, get_type_hints
from functools import wraps

logger = logging.getLogger(__name__)


class FunctionRegistry:
    """Registry for managing OpenAI function definitions and executors."""
    
    def __init__(self):
        self.functions: Dict[str, Callable] = {}
        self.definitions: List[Dict[str, Any]] = []
    
    def register(
        self,
        name: Optional[str] = None,
        description: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None
    ):
        """
        Decorator to register a function for OpenAI function calling.
        
        Args:
            name: Function name (defaults to function.__name__)
            description: Function description
            parameters: JSON Schema for parameters (auto-generated if None)
        
        Example:
            @registry.register(description="Get current weather")
            async def get_weather(location: str, unit: str = "celsius"):
                return {"temp": 22, "unit": unit}
        """
        def decorator(func: Callable) -> Callable:
            func_name = name or func.__name__
            
            # Generate schema from type hints if not provided
            if parameters is None:
                params_schema = self._generate_schema_from_hints(func)
            else:
                params_schema = parameters
            
            # Create function definition
            function_def = {
                "name": func_name,
                "description": description or func.__doc__ or f"Execute {func_name}",
                "parameters": params_schema
            }
            
            # Register
            self.functions[func_name] = func
            self.definitions.append(function_def)
            
            logger.info(f"Registered function: {func_name}")
            
            @wraps(func)
            async def wrapper(*args, **kwargs):
                return await func(*args, **kwargs)
            
            return wrapper
        
        return decorator
    
    def _generate_schema_from_hints(self, func: Callable) -> Dict[str, Any]:
        """Generate JSON Schema from function type hints."""
        type_hints = get_type_hints(func)
        sig = inspect.signature(func)
        
        properties = {}
        required = []
        
        for param_name, param in sig.parameters.items():
            if param_name == 'self':
                continue
            
            param_type = type_hints.get(param_name, str)
            
            # Map Python types to JSON Schema types
            schema_type = self._python_type_to_schema(param_type)
            properties[param_name] = schema_type
            
            # Check if required (no default value)
            if param.default == inspect.Parameter.empty:
                required.append(param_name)
        
        return {
            "type": "object",
            "properties": properties,
            "required": required
        }
    
    def _python_type_to_schema(self, python_type) -> Dict[str, Any]:
        """Convert Python type to JSON Schema type."""
        type_mapping = {
            str: {"type": "string"},
            int: {"type": "integer"},
            float: {"type": "number"},
            bool: {"type": "boolean"},
            list: {"type": "array"},
            dict: {"type": "object"}
        }
        
        return type_mapping.get(python_type, {"type": "string"})
    
    def get_function(self, name: str) -> Optional[Callable]:
        """Get function by name."""
        return self.functions.get(name)
    
    def get_definitions(self) -> List[Dict[str, Any]]:
        """Get all function definitions for OpenAI API."""
        return self.definitions
    
    async def execute(self, name: str, arguments: Dict[str, Any]) -> Any:
        """
        Execute a registered function.
        
        Args:
            name: Function name
            arguments: Function arguments
            
        Returns:
            Function result
        """
        func = self.get_function(name)
        if not func:
            raise ValueError(f"Function {name} not registered")
        
        try:
            logger.info(f"Executing function: {name} with args: {arguments}")
            
            # Execute function (handle both sync and async)
            if inspect.iscoroutinefunction(func):
                result = await func(**arguments)
            else:
                result = func(**arguments)
            
            logger.info(f"Function {name} executed successfully")
            return result
        
        except Exception as e:
            logger.error(f"Function execution error: {e}")
            raise


# Example function definitions for common use cases

# Weather function
def create_weather_function():
    """Example weather function."""
    return {
        "name": "get_weather",
        "description": "Get current weather for a location",
        "parameters": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "City and state, e.g. San Francisco, CA"
                },
                "unit": {
                    "type": "string",
                    "enum": ["celsius", "fahrenheit"],
                    "description": "Temperature unit"
                }
            },
            "required": ["location"]
        }
    }

async def get_weather(location: str, unit: str = "celsius") -> Dict[str, Any]:
    """Get weather data (example implementation)."""
    # In production, call actual weather API
    return {
        "location": location,
        "temperature": 72,
        "unit": unit,
        "conditions": "sunny"
    }


# Database query function
def create_db_query_function():
    """Example database query function."""
    return {
        "name": "query_database",
        "description": "Query the database with natural language",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Natural language query"
                },
                "collection": {
                    "type": "string",
                    "description": "Database collection name"
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum results to return"
                }
            },
            "required": ["query", "collection"]
        }
    }

async def query_database(query: str, collection: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Query database (example implementation)."""
    # In production, convert query to MongoDB query and execute
    return [
        {"id": 1, "data": "example"},
        {"id": 2, "data": "example2"}
    ]


# Search function
def create_search_function():
    """Example search function."""
    return {
        "name": "search_web",
        "description": "Search the web for information",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query"
                },
                "num_results": {
                    "type": "integer",
                    "description": "Number of results to return"
                }
            },
            "required": ["query"]
        }
    }

async def search_web(query: str, num_results: int = 5) -> List[Dict[str, Any]]:
    """Search web (example implementation)."""
    # In production, call search API
    return [
        {"title": "Result 1", "url": "https://example.com/1", "snippet": "..."},
        {"title": "Result 2", "url": "https://example.com/2", "snippet": "..."}
    ]


# Complete example with registry
def create_example_registry() -> FunctionRegistry:
    """Create a registry with example functions."""
    registry = FunctionRegistry()
    
    @registry.register(description="Get current weather for a location")
    async def get_weather(location: str, unit: str = "celsius"):
        """Get weather data."""
        return {
            "location": location,
            "temperature": 72,
            "unit": unit,
            "conditions": "sunny"
        }
    
    @registry.register(description="Search the web")
    async def search_web(query: str, num_results: int = 5):
        """Search web."""
        return [
            {"title": f"Result {i}", "url": f"https://example.com/{i}"}
            for i in range(num_results)
        ]
    
    @registry.register(description="Calculate mathematical expression")
    async def calculate(expression: str):
        """Calculate math expression."""
        try:
            # Safe eval for basic math only
            result = eval(expression, {"__builtins__": {}}, {})
            return {"result": result, "expression": expression}
        except Exception as e:
            return {"error": str(e)}
    
    return registry


# Flask integration example
def create_function_calling_route(app, openai_client, function_registry):
    """
    Create Flask route for function calling.
    
    Args:
        app: Flask app or blueprint
        openai_client: OpenAIClientWrapper instance
        function_registry: FunctionRegistry instance
    """
    from flask import request, jsonify
    import asyncio
    
    @app.route('/api/chat/with-functions', methods=['POST'])
    def chat_with_functions():
        """Chat endpoint with function calling."""
        try:
            data = request.get_json()
            messages = data.get('messages', [])
            model = data.get('model', 'gpt-4o-mini')
            
            if not messages:
                return jsonify({"error": "Messages required"}), 400
            
            async def process():
                # Get function definitions
                functions = function_registry.get_definitions()
                
                # Create function map
                function_map = {
                    name: func for name, func in function_registry.functions.items()
                }
                
                # Call OpenAI with functions
                response = await openai_client.chat_with_functions(
                    messages=messages,
                    functions=functions,
                    function_map=function_map,
                    model=model,
                    auto_execute=True
                )
                
                return response
            
            # Run async function
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(process())
                return jsonify(result)
            finally:
                loop.close()
        
        except Exception as e:
            logger.error(f"Function calling error: {e}")
            return jsonify({"error": str(e)}), 500


# Example usage
if __name__ == "__main__":
    import asyncio
    import sys
    sys.path.append('..')
    from openai_client import OpenAIClientWrapper
    
    async def main():
        # Create registry
        registry = create_example_registry()
        
        # Create client
        client = OpenAIClientWrapper()
        
        # Test function calling
        messages = [
            {"role": "user", "content": "What's the weather in San Francisco?"}
        ]
        
        response = await client.chat_with_functions(
            messages=messages,
            functions=registry.get_definitions(),
            function_map={name: func for name, func in registry.functions.items()},
            auto_execute=True
        )
        
        print("Response:", response.get("content"))
        if "function_call" in response:
            print("Function called:", response["function_call"])
    
    asyncio.run(main())
