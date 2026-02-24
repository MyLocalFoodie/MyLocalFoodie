#!/usr/bin/env python3
"""
Token Counter and Cost Estimator for Claude API

Provides utilities for:
1. Estimating token counts
2. Calculating costs
3. Optimizing prompt caching
4. Analyzing conversation costs
"""

import json
import sys
from typing import Dict, List, Any, Optional
from datetime import datetime


# Pricing per 1M tokens (as of 2024)
PRICING = {
    "claude-opus-4-20250514": {
        "input": 15.00,
        "output": 75.00,
        "cache_write": 18.75,  # 25% more than input
        "cache_read": 1.50     # 90% less than input
    },
    "claude-sonnet-4-20250514": {
        "input": 3.00,
        "output": 15.00,
        "cache_write": 3.75,
        "cache_read": 0.30
    },
    "claude-haiku-4-20250514": {
        "input": 0.80,
        "output": 4.00,
        "cache_write": 1.00,
        "cache_read": 0.08
    }
}


def estimate_tokens(text: str) -> int:
    """
    Estimate token count from text.
    Rule of thumb: 1 token ≈ 4 characters or 0.75 words
    """
    char_count = len(text)
    word_count = len(text.split())
    
    # Use the more conservative estimate
    token_estimate = max(char_count // 4, int(word_count / 0.75))
    
    return token_estimate


def estimate_message_tokens(messages: List[Dict[str, str]]) -> Dict[str, int]:
    """Estimate tokens for a message list."""
    total = 0
    breakdown = {}
    
    for i, msg in enumerate(messages):
        role = msg.get("role", "user")
        content = msg.get("content", "")
        
        # Convert content to string if it's a list
        if isinstance(content, list):
            content = json.dumps(content)
        
        msg_tokens = estimate_tokens(str(content))
        total += msg_tokens
        
        breakdown[f"{role}_{i}"] = msg_tokens
    
    # Add overhead for message formatting (~10 tokens per message)
    overhead = len(messages) * 10
    total += overhead
    
    return {
        "total": total,
        "overhead": overhead,
        "breakdown": breakdown
    }


def calculate_cost(
    model: str,
    input_tokens: int,
    output_tokens: int,
    cache_creation_tokens: int = 0,
    cache_read_tokens: int = 0
) -> Dict[str, float]:
    """Calculate cost breakdown for a request."""
    
    if model not in PRICING:
        model = "claude-sonnet-4-20250514"  # Default
    
    pricing = PRICING[model]
    
    # Calculate individual costs (per million tokens)
    input_cost = (input_tokens * pricing["input"]) / 1_000_000
    output_cost = (output_tokens * pricing["output"]) / 1_000_000
    cache_write_cost = (cache_creation_tokens * pricing["cache_write"]) / 1_000_000
    cache_read_cost = (cache_read_tokens * pricing["cache_read"]) / 1_000_000
    
    total_cost = input_cost + output_cost + cache_write_cost + cache_read_cost
    
    # Calculate savings from caching
    cache_savings = 0
    if cache_read_tokens > 0:
        # What it would have cost without caching
        non_cached_cost = (cache_read_tokens * pricing["input"]) / 1_000_000
        cache_savings = non_cached_cost - cache_read_cost
    
    return {
        "input_cost": input_cost,
        "output_cost": output_cost,
        "cache_write_cost": cache_write_cost,
        "cache_read_cost": cache_read_cost,
        "total_cost": total_cost,
        "cache_savings": cache_savings,
        "model": model
    }


def analyze_caching_opportunity(
    messages: List[Dict[str, str]],
    system_prompt: Optional[str] = None
) -> Dict[str, Any]:
    """Analyze potential for prompt caching."""
    
    analysis = {
        "cacheable_content": [],
        "total_cacheable_tokens": 0,
        "recommendations": []
    }
    
    # Check system prompt
    if system_prompt:
        tokens = estimate_tokens(system_prompt)
        if tokens >= 1024:
            analysis["cacheable_content"].append({
                "type": "system_prompt",
                "tokens": tokens,
                "priority": "high"
            })
            analysis["total_cacheable_tokens"] += tokens
            analysis["recommendations"].append(
                f"✅ System prompt ({tokens} tokens) is good candidate for caching"
            )
        else:
            analysis["recommendations"].append(
                f"⚠️ System prompt ({tokens} tokens) is below 1024 token minimum for caching"
            )
    
    # Check for repeated patterns in messages
    if len(messages) > 5:
        # Last 5 messages could be cached for conversation history
        recent_tokens = sum(
            estimate_tokens(str(msg.get("content", ""))) 
            for msg in messages[-5:]
        )
        
        if recent_tokens >= 1024:
            analysis["cacheable_content"].append({
                "type": "recent_history",
                "tokens": recent_tokens,
                "priority": "medium"
            })
            analysis["total_cacheable_tokens"] += recent_tokens
            analysis["recommendations"].append(
                f"✅ Recent conversation history ({recent_tokens} tokens) could be cached"
            )
    
    # Calculate potential savings
    if analysis["total_cacheable_tokens"] > 0:
        # Assume 3 requests to break even
        model = "claude-sonnet-4-20250514"
        pricing = PRICING[model]
        
        cache_write = (analysis["total_cacheable_tokens"] * pricing["cache_write"]) / 1_000_000
        normal_cost = (analysis["total_cacheable_tokens"] * pricing["input"]) / 1_000_000
        cache_read = (analysis["total_cacheable_tokens"] * pricing["cache_read"]) / 1_000_000
        
        # Cost for 3 requests (1 write + 2 reads)
        with_caching = cache_write + (cache_read * 2)
        without_caching = normal_cost * 3
        savings = without_caching - with_caching
        
        analysis["cost_projection"] = {
            "cacheable_tokens": analysis["total_cacheable_tokens"],
            "cost_with_caching_3_requests": with_caching,
            "cost_without_caching_3_requests": without_caching,
            "savings": savings,
            "savings_percentage": (savings / without_caching * 100) if without_caching > 0 else 0
        }
    
    return analysis


def estimate_conversation_cost(
    conversation_history: List[Dict[str, str]],
    model: str = "claude-sonnet-4-20250514",
    avg_response_tokens: int = 500
) -> Dict[str, Any]:
    """Estimate total cost of a conversation."""
    
    # Calculate cumulative costs
    turn_costs = []
    cumulative_cost = 0
    
    messages = []
    for i, msg in enumerate(conversation_history):
        messages.append(msg)
        
        if msg["role"] == "user":
            # Estimate input tokens (all previous messages)
            input_estimate = estimate_message_tokens(messages)["total"]
            
            # Estimate output tokens for assistant response
            output_estimate = avg_response_tokens
            
            # Calculate cost for this turn
            cost = calculate_cost(model, input_estimate, output_estimate)
            cumulative_cost += cost["total_cost"]
            
            turn_costs.append({
                "turn": (i // 2) + 1,
                "input_tokens": input_estimate,
                "output_tokens": output_estimate,
                "cost": cost["total_cost"],
                "cumulative_cost": cumulative_cost
            })
    
    return {
        "total_turns": len(turn_costs),
        "total_cost": cumulative_cost,
        "avg_cost_per_turn": cumulative_cost / len(turn_costs) if turn_costs else 0,
        "turn_breakdown": turn_costs,
        "model": model
    }


def compare_models(
    messages: List[Dict[str, str]],
    output_tokens: int = 500
) -> Dict[str, Any]:
    """Compare costs across different Claude models."""
    
    input_tokens = estimate_message_tokens(messages)["total"]
    
    comparisons = {}
    for model, pricing in PRICING.items():
        cost = calculate_cost(model, input_tokens, output_tokens)
        comparisons[model] = {
            "total_cost": cost["total_cost"],
            "cost_per_million_input": pricing["input"],
            "cost_per_million_output": pricing["output"]
        }
    
    # Find cheapest and most expensive
    sorted_models = sorted(comparisons.items(), key=lambda x: x[1]["total_cost"])
    cheapest = sorted_models[0]
    most_expensive = sorted_models[-1]
    
    savings = most_expensive[1]["total_cost"] - cheapest[1]["total_cost"]
    savings_pct = (savings / most_expensive[1]["total_cost"] * 100)
    
    return {
        "comparisons": comparisons,
        "cheapest_model": cheapest[0],
        "most_expensive_model": most_expensive[0],
        "potential_savings": savings,
        "savings_percentage": savings_pct
    }


def main():
    """CLI interface for token counting and cost estimation."""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python token_counter.py estimate <text>")
        print("  python token_counter.py cost <input_tokens> <output_tokens> [model]")
        print("  python token_counter.py analyze <conversation.json>")
        print("  python token_counter.py compare <messages.json>")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "estimate":
        # Estimate tokens for text
        text = " ".join(sys.argv[2:])
        tokens = estimate_tokens(text)
        print(f"📊 Token Estimation")
        print(f"   Text length: {len(text)} characters")
        print(f"   Estimated tokens: {tokens}")
        print(f"   Words: {len(text.split())}")
        
    elif command == "cost":
        # Calculate cost
        if len(sys.argv) < 4:
            print("Usage: python token_counter.py cost <input_tokens> <output_tokens> [model]")
            sys.exit(1)
        
        input_tokens = int(sys.argv[2])
        output_tokens = int(sys.argv[3])
        model = sys.argv[4] if len(sys.argv) > 4 else "claude-sonnet-4-20250514"
        
        cost = calculate_cost(model, input_tokens, output_tokens)
        
        print(f"💰 Cost Calculation ({model})")
        print(f"   Input tokens: {input_tokens:,}")
        print(f"   Output tokens: {output_tokens:,}")
        print(f"   Input cost: ${cost['input_cost']:.6f}")
        print(f"   Output cost: ${cost['output_cost']:.6f}")
        print(f"   Total cost: ${cost['total_cost']:.6f}")
        
    elif command == "analyze":
        # Analyze conversation file
        if len(sys.argv) < 3:
            print("Usage: python token_counter.py analyze <conversation.json>")
            sys.exit(1)
        
        with open(sys.argv[2], 'r') as f:
            data = json.load(f)
        
        messages = data.get("messages", [])
        system = data.get("system")
        
        # Token estimates
        token_est = estimate_message_tokens(messages)
        print(f"📊 Conversation Analysis")
        print(f"   Total messages: {len(messages)}")
        print(f"   Estimated tokens: {token_est['total']:,}")
        
        # Cost estimate
        cost_est = estimate_conversation_cost(messages)
        print(f"\n💰 Cost Estimate")
        print(f"   Total turns: {cost_est['total_turns']}")
        print(f"   Estimated total cost: ${cost_est['total_cost']:.6f}")
        print(f"   Avg cost per turn: ${cost_est['avg_cost_per_turn']:.6f}")
        
        # Caching analysis
        cache_analysis = analyze_caching_opportunity(messages, system)
        print(f"\n💾 Caching Opportunities")
        print(f"   Cacheable tokens: {cache_analysis['total_cacheable_tokens']:,}")
        for rec in cache_analysis['recommendations']:
            print(f"   {rec}")
        
        if "cost_projection" in cache_analysis:
            proj = cache_analysis["cost_projection"]
            print(f"\n   With caching (3 requests): ${proj['cost_with_caching_3_requests']:.6f}")
            print(f"   Without caching (3 requests): ${proj['cost_without_caching_3_requests']:.6f}")
            print(f"   Potential savings: ${proj['savings']:.6f} ({proj['savings_percentage']:.1f}%)")
        
    elif command == "compare":
        # Compare models
        if len(sys.argv) < 3:
            print("Usage: python token_counter.py compare <messages.json>")
            sys.exit(1)
        
        with open(sys.argv[2], 'r') as f:
            data = json.load(f)
        
        messages = data.get("messages", [])
        comparison = compare_models(messages)
        
        print(f"⚖️ Model Comparison")
        print(f"   Cheapest: {comparison['cheapest_model']}")
        print(f"   Most expensive: {comparison['most_expensive_model']}")
        print(f"   Potential savings: ${comparison['potential_savings']:.6f}")
        print(f"   Savings: {comparison['savings_percentage']:.1f}%")
        
        print(f"\n   Detailed comparison:")
        for model, data in comparison['comparisons'].items():
            print(f"   {model}: ${data['total_cost']:.6f}")
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
