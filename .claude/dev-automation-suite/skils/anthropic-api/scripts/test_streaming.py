#!/usr/bin/env python3
"""
Claude Streaming Validation Script

Tests streaming implementation to ensure:
1. Connection establishes correctly
2. Events are parsed properly
3. Text chunks accumulate correctly
4. Completion is detected
5. Errors are handled
"""

import os
import sys
import time
import json
from datetime import datetime
import anthropic


def test_basic_streaming():
    """Test basic streaming functionality."""
    print("\n" + "=" * 70)
    print("Test 1: Basic Streaming")
    print("=" * 70)
    
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("❌ ANTHROPIC_API_KEY environment variable not set")
        return False
    
    client = anthropic.Anthropic(api_key=api_key)
    
    try:
        full_response = ""
        chunk_count = 0
        start_time = time.time()
        
        print("\n📡 Starting stream...")
        
        with client.messages.stream(
            model="claude-sonnet-4-20250514",
            max_tokens=200,
            messages=[{"role": "user", "content": "Count from 1 to 10."}]
        ) as stream:
            for event in stream:
                if event.type == "content_block_delta":
                    text = event.delta.text
                    full_response += text
                    chunk_count += 1
                    print(text, end="", flush=True)
        
        elapsed = time.time() - start_time
        
        print(f"\n\n✅ Stream completed successfully")
        print(f"   - Chunks received: {chunk_count}")
        print(f"   - Total characters: {len(full_response)}")
        print(f"   - Time elapsed: {elapsed:.2f}s")
        print(f"   - Avg chunk size: {len(full_response)/chunk_count:.1f} chars")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Stream failed: {e}")
        return False


def test_streaming_with_tools():
    """Test streaming with tool use."""
    print("\n" + "=" * 70)
    print("Test 2: Streaming with Tool Use")
    print("=" * 70)
    
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("❌ ANTHROPIC_API_KEY environment variable not set")
        return False
    
    client = anthropic.Anthropic(api_key=api_key)
    
    tools = [
        {
            "name": "get_weather",
            "description": "Get current weather for a location",
            "input_schema": {
                "type": "object",
                "properties": {
                    "location": {"type": "string", "description": "City name"}
                },
                "required": ["location"]
            }
        }
    ]
    
    try:
        print("\n📡 Starting stream with tools...")
        
        tool_used = False
        text_chunks = []
        
        with client.messages.stream(
            model="claude-sonnet-4-20250514",
            max_tokens=500,
            tools=tools,
            messages=[{"role": "user", "content": "What's the weather in Boston?"}]
        ) as stream:
            for event in stream:
                if event.type == "content_block_start":
                    if hasattr(event.content_block, 'name'):
                        tool_used = True
                        print(f"\n🔧 Tool call detected: {event.content_block.name}")
                
                elif event.type == "content_block_delta":
                    if hasattr(event.delta, 'text'):
                        text = event.delta.text
                        text_chunks.append(text)
                        print(text, end="", flush=True)
                    elif hasattr(event.delta, 'partial_json'):
                        print(f"\n   Tool input: {event.delta.partial_json}", end="", flush=True)
        
        print(f"\n\n✅ Stream with tools completed")
        print(f"   - Tool was called: {tool_used}")
        print(f"   - Text chunks: {len(text_chunks)}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Stream with tools failed: {e}")
        return False


def test_streaming_error_handling():
    """Test error handling in streaming."""
    print("\n" + "=" * 70)
    print("Test 3: Error Handling")
    print("=" * 70)
    
    # Test with invalid API key
    client = anthropic.Anthropic(api_key="invalid-key")
    
    try:
        print("\n📡 Testing with invalid API key...")
        
        with client.messages.stream(
            model="claude-sonnet-4-20250514",
            max_tokens=100,
            messages=[{"role": "user", "content": "Hello"}]
        ) as stream:
            for event in stream:
                pass
        
        print("❌ Should have raised an error")
        return False
        
    except anthropic.AuthenticationError as e:
        print(f"✅ Correctly caught authentication error: {type(e).__name__}")
        return True
    except Exception as e:
        print(f"⚠️ Unexpected error type: {type(e).__name__}: {e}")
        return False


def test_streaming_performance():
    """Test streaming performance metrics."""
    print("\n" + "=" * 70)
    print("Test 4: Performance Metrics")
    print("=" * 70)
    
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("❌ ANTHROPIC_API_KEY environment variable not set")
        return False
    
    client = anthropic.Anthropic(api_key=api_key)
    
    try:
        print("\n📡 Measuring streaming performance...")
        
        metrics = {
            "first_byte_time": None,
            "total_time": None,
            "chunk_count": 0,
            "total_chars": 0,
            "chunk_times": []
        }
        
        start_time = time.time()
        last_chunk_time = start_time
        
        with client.messages.stream(
            model="claude-sonnet-4-20250514",
            max_tokens=500,
            messages=[{"role": "user", "content": "Write a short paragraph about AI."}]
        ) as stream:
            for event in stream:
                if event.type == "content_block_delta":
                    current_time = time.time()
                    
                    if metrics["first_byte_time"] is None:
                        metrics["first_byte_time"] = current_time - start_time
                    
                    chunk_time = current_time - last_chunk_time
                    metrics["chunk_times"].append(chunk_time)
                    
                    text = event.delta.text
                    metrics["chunk_count"] += 1
                    metrics["total_chars"] += len(text)
                    
                    print(text, end="", flush=True)
                    last_chunk_time = current_time
        
        metrics["total_time"] = time.time() - start_time
        
        print(f"\n\n✅ Performance metrics:")
        print(f"   - Time to first byte: {metrics['first_byte_time']:.3f}s")
        print(f"   - Total time: {metrics['total_time']:.3f}s")
        print(f"   - Chunks received: {metrics['chunk_count']}")
        print(f"   - Total characters: {metrics['total_chars']}")
        print(f"   - Avg chunk time: {sum(metrics['chunk_times'])/len(metrics['chunk_times'])*1000:.1f}ms")
        print(f"   - Throughput: {metrics['total_chars']/metrics['total_time']:.1f} chars/sec")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Performance test failed: {e}")
        return False


def test_streaming_conversation():
    """Test streaming with conversation history."""
    print("\n" + "=" * 70)
    print("Test 5: Streaming with Conversation History")
    print("=" * 70)
    
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("❌ ANTHROPIC_API_KEY environment variable not set")
        return False
    
    client = anthropic.Anthropic(api_key=api_key)
    
    try:
        print("\n📡 Testing multi-turn conversation...")
        
        messages = [
            {"role": "user", "content": "My name is Alice."},
            {"role": "assistant", "content": "Nice to meet you, Alice!"},
            {"role": "user", "content": "What's my name?"}
        ]
        
        response_text = ""
        
        with client.messages.stream(
            model="claude-sonnet-4-20250514",
            max_tokens=100,
            messages=messages
        ) as stream:
            for event in stream:
                if event.type == "content_block_delta":
                    text = event.delta.text
                    response_text += text
                    print(text, end="", flush=True)
        
        print(f"\n\n✅ Conversation history maintained")
        
        # Check if name was remembered
        if "alice" in response_text.lower():
            print(f"   ✅ Name correctly recalled in response")
            return True
        else:
            print(f"   ⚠️ Name may not have been recalled")
            return False
        
    except Exception as e:
        print(f"\n❌ Conversation test failed: {e}")
        return False


def generate_report(results):
    """Generate test report."""
    print("\n" + "=" * 70)
    print("Test Report Summary")
    print("=" * 70)
    
    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    
    print(f"\nTests Run: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    print(f"Success Rate: {passed/total*100:.1f}%")
    
    print(f"\nDetailed Results:")
    for result in results:
        status = "✅ PASS" if result["passed"] else "❌ FAIL"
        print(f"  {status} - {result['name']}")
    
    # Save results to file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = f"streaming_test_report_{timestamp}.json"
    
    with open(report_file, 'w') as f:
        json.dump({
            "timestamp": timestamp,
            "total": total,
            "passed": passed,
            "failed": total - passed,
            "results": results
        }, f, indent=2)
    
    print(f"\n📄 Report saved to: {report_file}")
    
    return passed == total


def main():
    """Run all streaming tests."""
    print("=" * 70)
    print("Claude Streaming Validation Test Suite")
    print("=" * 70)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Check for API key
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("\n⚠️ Set ANTHROPIC_API_KEY environment variable before running tests")
        print("   export ANTHROPIC_API_KEY='your-api-key'")
        sys.exit(1)
    
    # Run all tests
    results = []
    
    tests = [
        ("Basic Streaming", test_basic_streaming),
        ("Streaming with Tools", test_streaming_with_tools),
        ("Error Handling", test_streaming_error_handling),
        ("Performance Metrics", test_streaming_performance),
        ("Conversation History", test_streaming_conversation)
    ]
    
    for test_name, test_func in tests:
        try:
            passed = test_func()
            results.append({"name": test_name, "passed": passed})
        except Exception as e:
            print(f"\n❌ Test crashed: {e}")
            results.append({"name": test_name, "passed": False})
    
    # Generate report
    all_passed = generate_report(results)
    
    if all_passed:
        print("\n🎉 All tests passed!")
        sys.exit(0)
    else:
        print("\n⚠️ Some tests failed. Review the report for details.")
        sys.exit(1)


if __name__ == "__main__":
    main()
