-- SQL Database Schema for Claude Chat Integration
-- Compatible with PostgreSQL, MySQL, SQLite
-- Provides relational schema for conversation management

-- Conversations table
CREATE TABLE conversations (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL,
    title VARCHAR(255) DEFAULT 'New Conversation',
    system_prompt TEXT,
    
    -- Settings
    model VARCHAR(100) DEFAULT 'claude-sonnet-4-20250514',
    temperature DECIMAL(3,2) DEFAULT 1.00,
    
    -- Tracking
    total_tokens INTEGER DEFAULT 0,
    total_cost DECIMAL(10,6) DEFAULT 0.00,
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Indexes
    INDEX idx_user_id (user_id),
    INDEX idx_updated_at (updated_at),
    INDEX idx_user_updated (user_id, updated_at DESC)
);

-- Messages table
CREATE TABLE messages (
    id VARCHAR(36) PRIMARY KEY,
    conversation_id VARCHAR(36) NOT NULL,
    
    -- Content
    role ENUM('user', 'assistant') NOT NULL,
    content TEXT NOT NULL,
    
    -- Metadata
    token_count INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Tool use
    tool_calls JSON,  -- Array of tool call objects
    tool_results JSON,  -- Array of tool result objects
    
    -- Foreign key
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
    
    -- Indexes
    INDEX idx_conversation_id (conversation_id),
    INDEX idx_created_at (created_at)
);

-- Token usage logs
CREATE TABLE token_usage_logs (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL,
    conversation_id VARCHAR(36),
    
    -- Token counts
    input_tokens INTEGER NOT NULL,
    output_tokens INTEGER NOT NULL,
    cache_creation_tokens INTEGER DEFAULT 0,
    cache_read_tokens INTEGER DEFAULT 0,
    
    -- Cost
    cost DECIMAL(10,6),
    
    -- Metadata
    model VARCHAR(100) NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign key
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE SET NULL,
    
    -- Indexes
    INDEX idx_user_id (user_id),
    INDEX idx_conversation_id (conversation_id),
    INDEX idx_timestamp (timestamp),
    INDEX idx_user_timestamp (user_id, timestamp DESC)
);

-- User preferences
CREATE TABLE user_preferences (
    user_id VARCHAR(36) PRIMARY KEY,
    
    -- Default settings
    default_model VARCHAR(100) DEFAULT 'claude-sonnet-4-20250514',
    default_temperature DECIMAL(3,2) DEFAULT 1.00,
    default_system_prompt TEXT,
    
    -- UI preferences
    theme ENUM('light', 'dark') DEFAULT 'light',
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Example queries

-- Get recent conversations for a user
SELECT 
    c.id,
    c.title,
    c.updated_at,
    COUNT(m.id) as message_count,
    MAX(m.content) as last_message
FROM conversations c
LEFT JOIN messages m ON c.id = m.conversation_id
WHERE c.user_id = 'user123'
GROUP BY c.id
ORDER BY c.updated_at DESC
LIMIT 20;

-- Get conversation with all messages
SELECT 
    c.id,
    c.title,
    c.system_prompt,
    m.role,
    m.content,
    m.created_at
FROM conversations c
LEFT JOIN messages m ON c.id = m.conversation_id
WHERE c.id = 'conv123'
ORDER BY m.created_at ASC;

-- Get token usage stats for user
SELECT 
    DATE(timestamp) as date,
    SUM(input_tokens + output_tokens) as total_tokens,
    SUM(cost) as total_cost,
    COUNT(*) as request_count
FROM token_usage_logs
WHERE user_id = 'user123'
    AND timestamp >= DATE_SUB(NOW(), INTERVAL 7 DAY)
GROUP BY DATE(timestamp)
ORDER BY date DESC;

-- Get cache efficiency
SELECT 
    model,
    SUM(cache_read_tokens) as total_cache_reads,
    SUM(input_tokens) as total_input,
    (SUM(cache_read_tokens) / NULLIF(SUM(input_tokens + cache_read_tokens), 0) * 100) as cache_hit_rate
FROM token_usage_logs
WHERE user_id = 'user123'
    AND timestamp >= DATE_SUB(NOW(), INTERVAL 30 DAY)
GROUP BY model;

-- SQLAlchemy Models (Python)
"""
from sqlalchemy import Column, String, Integer, Float, Text, DateTime, ForeignKey, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

Base = declarative_base()

class MessageRole(enum.Enum):
    USER = "user"
    ASSISTANT = "assistant"

class Conversation(Base):
    __tablename__ = 'conversations'
    
    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), nullable=False, index=True)
    title = Column(String(255), default='New Conversation')
    system_prompt = Column(Text)
    
    # Settings
    model = Column(String(100), default='claude-sonnet-4-20250514')
    temperature = Column(Float, default=1.0)
    
    # Tracking
    total_tokens = Column(Integer, default=0)
    total_cost = Column(Float, default=0.0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
    token_logs = relationship("TokenUsageLog", back_populates="conversation")

class Message(Base):
    __tablename__ = 'messages'
    
    id = Column(String(36), primary_key=True)
    conversation_id = Column(String(36), ForeignKey('conversations.id'), nullable=False)
    
    # Content
    role = Column(Enum(MessageRole), nullable=False)
    content = Column(Text, nullable=False)
    
    # Metadata
    token_count = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    conversation = relationship("Conversation", back_populates="messages")

class TokenUsageLog(Base):
    __tablename__ = 'token_usage_logs'
    
    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), nullable=False, index=True)
    conversation_id = Column(String(36), ForeignKey('conversations.id'))
    
    # Token counts
    input_tokens = Column(Integer, nullable=False)
    output_tokens = Column(Integer, nullable=False)
    cache_creation_tokens = Column(Integer, default=0)
    cache_read_tokens = Column(Integer, default=0)
    
    # Cost
    cost = Column(Float)
    
    # Metadata
    model = Column(String(100), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    conversation = relationship("Conversation", back_populates="token_logs")
"""
