"""ChatService - Conversation orchestration with RAG context injection"""
import logging
from typing import List, Dict, Iterator, Optional
from datetime import datetime
from bson import ObjectId

from ..models import ChatConversation, ChatMessage
from ..services.persona_service import PersonaNotFoundError
from ..services.bedrock_service import BedrockRAGError, BedrockInferenceError
from ..utils.validators import validate_message_content, sanitize_input
from ..utils.formatters import format_conversation_history, format_rag_context
from ..system.constants import ROLE_USER, ROLE_ASSISTANT, DEFAULT_CONVERSATION_LIMIT

logger = logging.getLogger(__name__)


class ConversationNotFoundError(Exception):
    """Raised when conversation doesn't exist."""
    pass


class UnauthorizedError(Exception):
    """Raised when user doesn't own the conversation."""
    pass


class MessageValidationError(Exception):
    """Raised when message validation fails."""
    pass


class ChatService:
    """Orchestrates conversation lifecycle and coordinates other services."""

    def __init__(self, persona_service, bedrock_service, stream_service):
        self.persona_service = persona_service
        self.bedrock_service = bedrock_service
        self.stream_service = stream_service
        logger.info("ChatService initialized")

    def create_conversation(self, payroll_id: str, persona_id: str) -> ChatConversation:
        """
        Initialize new conversation.

        Args:
            payroll_id: User's payroll identifier
            persona_id: Persona to use for this conversation

        Returns:
            Created ChatConversation instance

        Raises:
            PersonaNotFoundError: If persona doesn't exist
        """
        # Validate persona exists
        persona_data = self.persona_service.get_persona(persona_id)

        # Create new conversation
        conversation = ChatConversation(
            payroll_id=payroll_id,
            persona_id=persona_id,
            messages=[],
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        conversation.save()

        logger.info(f"Created conversation {conversation.id} for {payroll_id} with persona {persona_id}")
        return conversation

    def list_conversations(self, payroll_id: str, limit: int = DEFAULT_CONVERSATION_LIMIT) -> List[Dict]:
        """
        Get user's conversation history.

        Args:
            payroll_id: User's payroll identifier
            limit: Maximum number of conversations to return

        Returns:
            List of conversation dicts sorted by updated_at desc
        """
        conversations = ChatConversation.objects(
            payroll_id=payroll_id,
            deleted_at=None
        ).order_by('-updated_at').limit(limit)

        result = []
        for conv in conversations:
            result.append({
                'id': str(conv.id),
                'persona_id': conv.persona_id,
                'message_count': len(conv.messages),
                'created_at': conv.created_at.isoformat(),
                'updated_at': conv.updated_at.isoformat(),
                'last_message': conv.messages[-1].content if conv.messages else None
            })

        logger.debug(f"Retrieved {len(result)} conversations for {payroll_id}")
        return result

    def get_conversation(self, conversation_id: str, payroll_id: str) -> ChatConversation:
        """
        Retrieve full conversation with ownership check.

        Args:
            conversation_id: Conversation ID
            payroll_id: User's payroll identifier

        Returns:
            ChatConversation instance

        Raises:
            ConversationNotFoundError: If conversation doesn't exist
            UnauthorizedError: If user doesn't own the conversation
        """
        try:
            conversation = ChatConversation.objects.get(
                id=ObjectId(conversation_id),
                deleted_at=None
            )
        except ChatConversation.DoesNotExist:
            raise ConversationNotFoundError(f"Conversation {conversation_id} not found")

        # Ownership check
        if conversation.payroll_id != payroll_id:
            logger.warning(f"Unauthorized access attempt: {payroll_id} tried to access {conversation_id}")
            raise UnauthorizedError("You don't have permission to access this conversation")

        return conversation

    def delete_conversation(self, conversation_id: str, payroll_id: str) -> bool:
        """
        Soft delete conversation with ownership check.

        Args:
            conversation_id: Conversation ID
            payroll_id: User's payroll identifier

        Returns:
            True if deleted successfully

        Raises:
            UnauthorizedError: If user doesn't own the conversation
        """
        conversation = self.get_conversation(conversation_id, payroll_id)

        # Soft delete
        conversation.deleted_at = datetime.utcnow()
        conversation.save()

        logger.info(f"Soft deleted conversation {conversation_id} for {payroll_id}")
        return True

    def send_message(self, conversation_id: str, payroll_id: str, content: str) -> Dict:
        """
        Append user message to conversation.

        Args:
            conversation_id: Conversation ID
            payroll_id: User's payroll identifier
            content: User message content

        Returns:
            Dict with message metadata

        Raises:
            MessageValidationError: If message validation fails
        """
        # Validate message content
        is_valid, error_msg = validate_message_content(content)
        if not is_valid:
            raise MessageValidationError(error_msg)

        # Sanitize input
        sanitized_content = sanitize_input(content)

        # Get conversation with ownership check
        conversation = self.get_conversation(conversation_id, payroll_id)

        # Create and append user message
        user_message = ChatMessage(
            role=ROLE_USER,
            content=sanitized_content,
            timestamp=datetime.utcnow(),
            metadata={}
        )

        conversation.messages.append(user_message)
        conversation.updated_at = datetime.utcnow()
        conversation.save()

        logger.info(f"Added user message to conversation {conversation_id}")

        return {
            'message_id': len(conversation.messages) - 1,
            'role': ROLE_USER,
            'content': sanitized_content,
            'timestamp': user_message.timestamp.isoformat()
        }

    def process_and_stream_response(
        self,
        conversation_id: str,
        payroll_id: str
    ) -> Iterator[str]:
        """
        Generate and stream AI response with RAG context.

        This is the core RAG orchestration flow:
        1. Validate conversation and get persona
        2. Retrieve RAG context from Bedrock Knowledge Base
        3. Inject context into persona system prompt
        4. Stream LLM response via Bedrock Converse API
        5. Aggregate and store complete response

        Args:
            conversation_id: Conversation ID
            payroll_id: User's payroll identifier

        Yields:
            SSE-formatted chunks

        Raises:
            ConversationNotFoundError: If conversation doesn't exist
            UnauthorizedError: If user doesn't own conversation
            PersonaNotFoundError: If persona doesn't exist
            BedrockRAGError: If RAG retrieval fails
            BedrockInferenceError: If LLM inference fails
        """
        try:
            # Step 1: Get conversation with ownership check
            conversation = self.get_conversation(conversation_id, payroll_id)

            # Get persona definition
            persona_data = self.persona_service.get_persona(conversation.persona_id)

            # Get last user message
            if not conversation.messages or conversation.messages[-1].role != ROLE_USER:
                raise MessageValidationError("No pending user message to respond to")

            last_user_message = conversation.messages[-1].content

            # Step 2: Retrieve RAG context from Bedrock Knowledge Base
            context_chunks = []
            knowledge_base_id = persona_data.get('tools', {}).get('file_search', {}).get('vector_store_id')

            if knowledge_base_id:
                try:
                    logger.debug(f"Retrieving RAG context for: {last_user_message[:100]}...")
                    context_chunks = self.bedrock_service.retrieve_context(
                        query=last_user_message,
                        knowledge_base_id=knowledge_base_id
                    )
                    logger.info(f"Retrieved {len(context_chunks)} context chunks")
                except BedrockRAGError as e:
                    logger.warning(f"RAG retrieval failed, continuing without context: {e}")
                    # Continue without RAG context if retrieval fails
            else:
                logger.debug(f"No knowledge base configured for persona {conversation.persona_id}")

            # Step 3: Inject RAG context into system prompt
            base_system_prompt = persona_data.get('system_prompt', '')

            if context_chunks:
                rag_context_str = format_rag_context(context_chunks)
                system_prompt = f"{base_system_prompt}\n\n## Relevant Context\n\n{rag_context_str}"
            else:
                system_prompt = base_system_prompt

            # Prepare conversation history (exclude last user message as it's passed separately)
            conversation_history = []
            for msg in conversation.messages[:-1]:
                conversation_history.append({
                    'role': msg.role,
                    'content': msg.content
                })

            # Step 4: Stream LLM response via Bedrock Converse API
            logger.debug("Starting Bedrock streaming response...")

            response_chunks = []
            bedrock_stream = self.bedrock_service.generate_response_stream(
                system_prompt=system_prompt,
                user_message=last_user_message,
                conversation_history=conversation_history
            )

            # Wrap Bedrock stream in SSE format and aggregate chunks
            for text_chunk in bedrock_stream:
                response_chunks.append(text_chunk)
                # Yield SSE-formatted chunk
                yield self.stream_service.format_sse_message(
                    {'chunk': text_chunk},
                    event_type='message'
                )

            # Step 5: Store complete assistant response
            full_response = ''.join(response_chunks)

            assistant_message = ChatMessage(
                role=ROLE_ASSISTANT,
                content=full_response,
                timestamp=datetime.utcnow(),
                metadata={
                    'rag_context_count': len(context_chunks),
                    'rag_sources': [chunk.get('source') for chunk in context_chunks[:3]],  # Top 3 sources
                    'knowledge_base_id': knowledge_base_id
                }
            )

            conversation.messages.append(assistant_message)
            conversation.updated_at = datetime.utcnow()
            conversation.save()

            logger.info(f"Completed streaming response for conversation {conversation_id}, {len(response_chunks)} chunks")

            # Send completion event
            yield self.stream_service.format_sse_message(
                {'status': 'complete', 'message_count': len(conversation.messages)},
                event_type='done'
            )

        except (ConversationNotFoundError, UnauthorizedError, PersonaNotFoundError) as e:
            logger.error(f"Error in process_and_stream_response: {e}")
            yield self.stream_service.error_message(e)

        except (BedrockRAGError, BedrockInferenceError) as e:
            logger.error(f"Bedrock error in streaming response: {e}")
            yield self.stream_service.error_message(e)

        except Exception as e:
            logger.error(f"Unexpected error in streaming response: {e}")
            yield self.stream_service.error_message(e)
