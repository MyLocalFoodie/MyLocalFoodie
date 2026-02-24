# Tool Use & Function Calling Patterns

## Overview

Claude's tool use enables function calling for file search, vector search, knowledge bases, file retrieval, and document editing. Tools are defined in the request and Claude decides when to invoke them.

## Tool Definition Schema

```python
tool_schema = {
    "name": "function_name",  # Snake_case, descriptive
    "description": "Clear description of what this tool does and when to use it",
    "input_schema": {
        "type": "object",
        "properties": {
            "param1": {
                "type": "string",
                "description": "What this parameter is for"
            },
            "param2": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Optional parameter"
            }
        },
        "required": ["param1"]  # List required parameters
    }
}
```

## File Search Tool

```python
{
    "name": "search_files",
    "description": "Search through uploaded documents using semantic search. Use when user asks about content in their files.",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Natural language search query"
            },
            "file_ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Optional list of specific file IDs to search within"
            },
            "max_results": {
                "type": "integer",
                "description": "Maximum number of results to return",
                "default": 5
            }
        },
        "required": ["query"]
    }
}
```

## Vector Search Tool

```python
{
    "name": "vector_search",
    "description": "Perform semantic similarity search across knowledge base embeddings",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Search query for semantic matching"
            },
            "collection": {
                "type": "string",
                "description": "Knowledge base collection to search",
                "enum": ["products", "documentation", "policies"]
            },
            "top_k": {
                "type": "integer",
                "description": "Number of most similar results to return",
                "default": 10
            },
            "threshold": {
                "type": "number",
                "description": "Minimum similarity score (0-1)",
                "default": 0.7
            }
        },
        "required": ["query", "collection"]
    }
}
```

## Knowledge Base Tool

```python
{
    "name": "query_knowledge_base",
    "description": "Query company knowledge base for specific subject matter expertise",
    "input_schema": {
        "type": "object",
        "properties": {
            "topic": {
                "type": "string",
                "description": "Subject matter topic",
                "enum": ["products", "policies", "procedures", "faq"]
            },
            "question": {
                "type": "string",
                "description": "Specific question about the topic"
            }
        },
        "required": ["topic", "question"]
    }
}
```

## File Retrieval Tool

```python
{
    "name": "retrieve_file",
    "description": "Retrieve full content of a specific file by ID",
    "input_schema": {
        "type": "object",
        "properties": {
            "file_id": {
                "type": "string",
                "description": "Unique identifier for the file"
            },
            "format": {
                "type": "string",
                "description": "Desired format for retrieval",
                "enum": ["raw", "markdown", "text"],
                "default": "text"
            }
        },
        "required": ["file_id"]
    }
}
```

## Document Editing Tool

```python
{
    "name": "edit_document",
    "description": "Make edits to a document based on user instructions",
    "input_schema": {
        "type": "object",
        "properties": {
            "file_id": {
                "type": "string",
                "description": "ID of document to edit"
            },
            "operation": {
                "type": "string",
                "description": "Type of edit operation",
                "enum": ["insert", "replace", "delete", "append"]
            },
            "location": {
                "type": "string",
                "description": "Where to make the edit (line number, section heading, etc.)"
            },
            "content": {
                "type": "string",
                "description": "Content to insert or replacement text"
            }
        },
        "required": ["file_id", "operation"]
    }
}
```

## Multi-Tool Request Flow

### 1. Initial Request with Tools
```python
import anthropic

client = anthropic.Anthropic(api_key="YOUR_API_KEY")

tools = [
    {
        "name": "search_files",
        "description": "Search uploaded documents",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"}
            },
            "required": ["query"]
        }
    }
]

response = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=4096,
    tools=tools,
    messages=[{"role": "user", "content": "Find my sales reports"}]
)
```

### 2. Handle Tool Use Response
```python
if response.stop_reason == "tool_use":
    tool_use_block = next(
        block for block in response.content 
        if block.type == "tool_use"
    )
    
    tool_name = tool_use_block.name
    tool_input = tool_use_block.input
    tool_use_id = tool_use_block.id
    
    # Execute the tool
    tool_result = execute_tool(tool_name, tool_input)
```

### 3. Provide Tool Results
```python
# Continue conversation with tool results
follow_up = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=4096,
    tools=tools,
    messages=[
        {"role": "user", "content": "Find my sales reports"},
        {"role": "assistant", "content": response.content},
        {
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": tool_use_id,
                    "content": tool_result
                }
            ]
        }
    ]
)
```

## Best Practices

### Tool Design
- **Clear descriptions**: Explain when and why to use each tool
- **Specific names**: Use descriptive, action-oriented names
- **Validate inputs**: Define required vs optional parameters
- **Error handling**: Return structured error messages

### Tool Execution
```python
def execute_tool(name: str, input: dict) -> str:
    """Execute tool and return result."""
    try:
        if name == "search_files":
            results = search_files_db(input["query"])
            return json.dumps(results)
        elif name == "vector_search":
            results = vector_search_db(
                input["query"], 
                input["collection"],
                top_k=input.get("top_k", 10)
            )
            return json.dumps(results)
        # ... other tools
    except Exception as e:
        return json.dumps({
            "error": str(e),
            "tool": name
        })
```

### Multi-Step Tool Chains
Claude can chain multiple tool calls:

```python
# User: "Find sales reports and summarize them"
# 
# Claude response 1: tool_use = search_files(query="sales reports")
# You provide: tool_result = [file1.pdf, file2.pdf]
#
# Claude response 2: tool_use = retrieve_file(file_id="file1.pdf")
# You provide: tool_result = "Q4 sales: $2M..."
#
# Claude response 3: Final summary based on retrieved content
```

### Parallel Tool Calls
Claude can request multiple tools simultaneously:

```python
# Response content can include multiple tool_use blocks
for block in response.content:
    if block.type == "tool_use":
        result = execute_tool(block.name, block.input)
        tool_results.append({
            "type": "tool_result",
            "tool_use_id": block.id,
            "content": result
        })
```

## Error Handling

### Tool Not Available
```python
{
    "type": "tool_result",
    "tool_use_id": "toolu_123",
    "content": json.dumps({
        "error": "Tool temporarily unavailable",
        "retry_after": 60
    }),
    "is_error": True
}
```

### Invalid Input
```python
{
    "type": "tool_result",
    "tool_use_id": "toolu_123",
    "content": json.dumps({
        "error": "Invalid file_id: file does not exist",
        "valid_file_ids": ["file1", "file2"]
    }),
    "is_error": True
}
```

## Integration with Knowledge Bases

```python
# Combine tool results with cached knowledge base
system_prompt = [
    {
        "type": "text",
        "text": "You are a helpful assistant with access to company documentation.",
        "cache_control": {"type": "ephemeral"}
    },
    {
        "type": "text",
        "text": f"Company Knowledge Base:\n{knowledge_base_content}",
        "cache_control": {"type": "ephemeral"}
    }
]

# When Claude uses tools, results augment the cached knowledge
response = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=4096,
    system=system_prompt,
    tools=tools,
    messages=messages
)
```
