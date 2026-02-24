#!/usr/bin/env python3
"""
OpenAI to Claude Migration Helper

This script helps migrate OpenAI API calls to Claude API calls by:
1. Converting request formats
2. Updating function definitions to tools
3. Adapting response parsing
4. Providing side-by-side comparison
"""

import json
import sys
from typing import Dict, List, Any, Optional


def convert_openai_to_claude(openai_request: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert OpenAI request format to Claude format.
    
    Args:
        openai_request: OpenAI API request dictionary
        
    Returns:
        Claude API request dictionary
    """
    messages = openai_request.get("messages", [])
    system_content = None
    claude_messages = []
    
    # Extract system message and convert others
    for msg in messages:
        if msg["role"] == "system":
            system_content = msg["content"]
        elif msg["role"] == "function":
            # Convert function responses to tool results
            claude_messages.append({
                "role": "user",
                "content": [{
                    "type": "tool_result",
                    "tool_use_id": msg.get("function_call_id", "unknown"),
                    "content": msg["content"]
                }]
            })
        else:
            claude_messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
    
    # Build Claude request
    claude_request = {
        "model": map_model(openai_request.get("model", "gpt-4")),
        "max_tokens": openai_request.get("max_tokens", 4096),
        "messages": claude_messages
    }
    
    # Add system prompt if present
    if system_content:
        claude_request["system"] = system_content
    
    # Add optional parameters
    if "temperature" in openai_request:
        claude_request["temperature"] = openai_request["temperature"]
    
    if "stream" in openai_request:
        claude_request["stream"] = openai_request["stream"]
    
    # Convert functions to tools
    if "functions" in openai_request:
        claude_request["tools"] = [
            convert_function_to_tool(func) 
            for func in openai_request["functions"]
        ]
    
    return claude_request


def map_model(openai_model: str) -> str:
    """Map OpenAI model to Claude equivalent."""
    mapping = {
        "gpt-4": "claude-opus-4-20250514",
        "gpt-4-turbo": "claude-sonnet-4-20250514",
        "gpt-4-turbo-preview": "claude-sonnet-4-20250514",
        "gpt-3.5-turbo": "claude-sonnet-4-20250514",
        "gpt-3.5-turbo-16k": "claude-sonnet-4-20250514"
    }
    return mapping.get(openai_model, "claude-sonnet-4-20250514")


def convert_function_to_tool(openai_function: Dict[str, Any]) -> Dict[str, Any]:
    """Convert OpenAI function to Claude tool format."""
    return {
        "name": openai_function["name"],
        "description": openai_function.get("description", ""),
        "input_schema": openai_function.get("parameters", {})
    }


def convert_tool_to_function(claude_tool: Dict[str, Any]) -> Dict[str, Any]:
    """Convert Claude tool to OpenAI function format."""
    return {
        "name": claude_tool["name"],
        "description": claude_tool.get("description", ""),
        "parameters": claude_tool.get("input_schema", {})
    }


def analyze_migration(openai_request: Dict[str, Any]) -> Dict[str, Any]:
    """
    Analyze OpenAI request and provide migration insights.
    
    Returns:
        Dictionary with analysis results
    """
    analysis = {
        "has_system_prompt": False,
        "has_functions": False,
        "has_streaming": False,
        "message_count": 0,
        "estimated_tokens": 0,
        "recommendations": []
    }
    
    messages = openai_request.get("messages", [])
    analysis["message_count"] = len(messages)
    
    # Check for system prompt
    if any(msg.get("role") == "system" for msg in messages):
        analysis["has_system_prompt"] = True
        analysis["recommendations"].append(
            "System prompt will be moved to separate 'system' parameter in Claude"
        )
    
    # Check for functions
    if "functions" in openai_request:
        analysis["has_functions"] = True
        analysis["recommendations"].append(
            f"Converting {len(openai_request['functions'])} functions to Claude tools"
        )
    
    # Check for streaming
    if openai_request.get("stream"):
        analysis["has_streaming"] = True
        analysis["recommendations"].append(
            "Streaming events will need adapter for Claude's event format"
        )
    
    # Estimate tokens (rough approximation)
    total_chars = sum(len(str(msg.get("content", ""))) for msg in messages)
    analysis["estimated_tokens"] = total_chars // 4
    
    # Check max_tokens
    if "max_tokens" not in openai_request:
        analysis["recommendations"].append(
            "max_tokens is REQUIRED for Claude (not optional like OpenAI)"
        )
    
    return analysis


def generate_migration_code(openai_request: Dict[str, Any]) -> str:
    """Generate Python code for the migration."""
    claude_request = convert_openai_to_claude(openai_request)
    
    code = f"""
# OpenAI Request (Before)
import openai

openai_response = openai.ChatCompletion.create(
    {format_dict_for_code(openai_request, indent=1)}
)

# Access response
text = openai_response.choices[0].message.content

# Claude Request (After)
import anthropic

client = anthropic.Anthropic(api_key="YOUR_API_KEY")

claude_response = client.messages.create(
    {format_dict_for_code(claude_request, indent=1)}
)

# Access response  
text = claude_response.content[0].text
"""
    return code


def format_dict_for_code(d: Dict[str, Any], indent: int = 0) -> str:
    """Format dictionary for code output."""
    lines = []
    for key, value in d.items():
        if isinstance(value, str):
            lines.append(f"    {key}=\"{value}\"")
        elif isinstance(value, (int, float, bool)):
            lines.append(f"    {key}={value}")
        elif isinstance(value, list):
            if len(value) > 0:
                lines.append(f"    {key}=[...]  # {len(value)} items")
            else:
                lines.append(f"    {key}=[]")
        elif isinstance(value, dict):
            lines.append(f"    {key}={{...}}")
    return ",\n".join(lines)


def main():
    """Main CLI interface."""
    if len(sys.argv) < 2:
        print("Usage: python migrate_openai_to_claude.py <openai_request.json>")
        print("\nOr pipe JSON:")
        print("  echo '{\"messages\": [...]}' | python migrate_openai_to_claude.py")
        sys.exit(1)
    
    # Read input
    if sys.argv[1] == "-":
        openai_request = json.load(sys.stdin)
    else:
        with open(sys.argv[1], 'r') as f:
            openai_request = json.load(f)
    
    # Perform analysis
    print("=" * 70)
    print("OpenAI to Claude Migration Analysis")
    print("=" * 70)
    
    analysis = analyze_migration(openai_request)
    
    print(f"\n📊 Request Analysis:")
    print(f"  - Messages: {analysis['message_count']}")
    print(f"  - Estimated tokens: {analysis['estimated_tokens']}")
    print(f"  - Has system prompt: {analysis['has_system_prompt']}")
    print(f"  - Has functions: {analysis['has_functions']}")
    print(f"  - Streaming enabled: {analysis['has_streaming']}")
    
    if analysis['recommendations']:
        print(f"\n💡 Recommendations:")
        for rec in analysis['recommendations']:
            print(f"  - {rec}")
    
    # Show conversion
    print(f"\n🔄 Converted Request:")
    print("-" * 70)
    claude_request = convert_openai_to_claude(openai_request)
    print(json.dumps(claude_request, indent=2))
    
    # Show code example
    print(f"\n💻 Migration Code:")
    print("-" * 70)
    print(generate_migration_code(openai_request))
    
    print("\n✅ Migration analysis complete!")


if __name__ == "__main__":
    main()
