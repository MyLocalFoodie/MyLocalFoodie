"""BedrockService - Amazon Bedrock Knowledge Base RAG + Converse API"""
import logging
from typing import List, Dict, Iterator, Optional

try:
    import boto3
    from botocore.exceptions import ClientError, BotoCoreError
except ImportError:
    boto3 = None  # type: ignore[assignment]
    ClientError = Exception  # type: ignore[misc,assignment]
    BotoCoreError = Exception  # type: ignore[misc,assignment]

from ..system.config import MaestroConfig
from ..system.constants import DEFAULT_RAG_RESULTS

logger = logging.getLogger(__name__)


class BedrockConnectionError(Exception):
    """Raised when Bedrock connection fails."""
    pass


class BedrockRAGError(Exception):
    """Raised when RAG retrieval fails."""
    pass


class BedrockInferenceError(Exception):
    """Raised when LLM inference fails."""
    pass


class BedrockService:
    """
    Amazon Bedrock integration for RAG and LLM streaming.

    Provides:
    - Knowledge Base retrieval for RAG context
    - Converse API streaming for real-time LLM responses
    - Health checks for Bedrock connectivity
    """

    def __init__(self):
        """Initialize Bedrock clients."""
        if boto3 is None:
            raise BedrockConnectionError(
                "boto3 is not installed. Install it with: pip install boto3"
            )
        try:
            # Initialize boto3 session with credentials
            session_kwargs = {
                'region_name': MaestroConfig.AWS_REGION
            }

            if MaestroConfig.AWS_ACCESS_KEY_ID and MaestroConfig.AWS_SECRET_ACCESS_KEY:
                session_kwargs['aws_access_key_id'] = MaestroConfig.AWS_ACCESS_KEY_ID
                session_kwargs['aws_secret_access_key'] = MaestroConfig.AWS_SECRET_ACCESS_KEY

            session = boto3.Session(**session_kwargs)

            # Bedrock Runtime for Converse API (LLM inference)
            self.bedrock_runtime = session.client('bedrock-runtime')

            # Bedrock Agent Runtime for Knowledge Base retrieval (RAG)
            self.bedrock_agent_runtime = session.client('bedrock-agent-runtime')

            logger.info(f"BedrockService initialized with region: {MaestroConfig.AWS_REGION}")

        except (ClientError, BotoCoreError) as e:
            logger.error(f"Failed to initialize Bedrock clients: {e}")
            raise BedrockConnectionError(f"Bedrock initialization failed: {e}")

    def retrieve_context(
        self,
        query: str,
        knowledge_base_id: str,
        max_results: int = DEFAULT_RAG_RESULTS
    ) -> List[Dict]:
        """
        Retrieve relevant context from Amazon Bedrock Knowledge Base.

        Args:
            query: User's query text
            knowledge_base_id: Bedrock Knowledge Base ID
            max_results: Maximum number of context chunks to retrieve

        Returns:
            List of context chunks with 'text' and 'source' metadata

        Raises:
            BedrockRAGError: If retrieval fails
        """
        try:
            logger.debug(f"Retrieving context from KB {knowledge_base_id} for query: {query[:100]}...")

            # Query Bedrock Knowledge Base
            response = self.bedrock_agent_runtime.retrieve(
                knowledgeBaseId=knowledge_base_id,
                retrievalQuery={
                    'text': query
                },
                retrievalConfiguration={
                    'vectorSearchConfiguration': {
                        'numberOfResults': max_results
                    }
                }
            )

            # Extract and format context chunks
            context_chunks = []
            for result in response.get('retrievalResults', []):
                chunk = {
                    'text': result.get('content', {}).get('text', ''),
                    'source': result.get('location', {}).get('s3Location', {}).get('uri', 'Unknown'),
                    'score': result.get('score', 0.0),
                    'metadata': result.get('metadata', {})
                }
                context_chunks.append(chunk)

            logger.info(f"Retrieved {len(context_chunks)} context chunks from Knowledge Base")
            return context_chunks

        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_message = e.response.get('Error', {}).get('Message', str(e))
            logger.error(f"Bedrock RAG retrieval failed [{error_code}]: {error_message}")
            raise BedrockRAGError(f"Knowledge Base retrieval failed: {error_message}")

        except Exception as e:
            logger.error(f"Unexpected error during RAG retrieval: {e}")
            raise BedrockRAGError(f"RAG retrieval error: {e}")

    def generate_response_stream(
        self,
        system_prompt: str,
        user_message: str,
        conversation_history: Optional[List[Dict]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> Iterator[str]:
        """
        Generate streaming LLM response using Bedrock Converse API.

        Args:
            system_prompt: System prompt (includes persona + RAG context)
            user_message: Current user message
            conversation_history: Previous messages [{'role': 'user|assistant', 'content': '...'}]
            temperature: Sampling temperature (default from config)
            max_tokens: Max response tokens (default from config)

        Yields:
            Text chunks from streaming response

        Raises:
            BedrockInferenceError: If LLM inference fails
        """
        try:
            # Prepare conversation messages
            messages = []

            # Add conversation history if provided
            if conversation_history:
                for msg in conversation_history:
                    messages.append({
                        'role': msg['role'],
                        'content': [{'text': msg['content']}]
                    })

            # Add current user message
            messages.append({
                'role': 'user',
                'content': [{'text': user_message}]
            })

            # Prepare inference configuration
            inference_config = {
                'temperature': temperature if temperature is not None else MaestroConfig.BEDROCK_TEMPERATURE,
                'maxTokens': max_tokens if max_tokens is not None else MaestroConfig.BEDROCK_MAX_TOKENS
            }

            logger.debug(f"Starting Bedrock Converse stream with model: {MaestroConfig.BEDROCK_MODEL_ID}")

            # Call Bedrock Converse API with streaming
            response = self.bedrock_runtime.converse_stream(
                modelId=MaestroConfig.BEDROCK_MODEL_ID,
                messages=messages,
                system=[{'text': system_prompt}],
                inferenceConfig=inference_config
            )

            # Stream response chunks
            stream = response.get('stream')
            if not stream:
                raise BedrockInferenceError("No stream returned from Bedrock Converse API")

            chunk_count = 0
            for event in stream:
                # Extract text delta from content block delta events
                if 'contentBlockDelta' in event:
                    delta = event['contentBlockDelta'].get('delta', {})
                    if 'text' in delta:
                        text_chunk = delta['text']
                        chunk_count += 1
                        yield text_chunk

                # Handle stream end
                elif 'messageStop' in event:
                    logger.info(f"Stream completed with {chunk_count} chunks")
                    break

                # Handle errors in stream
                elif 'internalServerException' in event or 'modelStreamErrorException' in event:
                    error_msg = event.get('internalServerException', event.get('modelStreamErrorException', {}))
                    logger.error(f"Stream error: {error_msg}")
                    raise BedrockInferenceError(f"Stream error: {error_msg}")

        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_message = e.response.get('Error', {}).get('Message', str(e))
            logger.error(f"Bedrock inference failed [{error_code}]: {error_message}")
            raise BedrockInferenceError(f"LLM inference failed: {error_message}")

        except Exception as e:
            logger.error(f"Unexpected error during LLM inference: {e}")
            raise BedrockInferenceError(f"Inference error: {e}")

    def health_check(self) -> Dict:
        """
        Verify Bedrock connectivity and configuration.

        Returns:
            Dict with status and details
        """
        status = {
            'bedrock_runtime': False,
            'bedrock_agent_runtime': False,
            'knowledge_base_configured': False,
            'model_id': MaestroConfig.BEDROCK_MODEL_ID,
            'region': MaestroConfig.AWS_REGION,
            'errors': []
        }

        # Check Bedrock Runtime (Converse API)
        try:
            # Simple API call to verify connectivity
            self.bedrock_runtime.list_foundation_models(byProvider='anthropic')
            status['bedrock_runtime'] = True
        except Exception as e:
            status['errors'].append(f"Bedrock Runtime unavailable: {e}")
            logger.warning(f"Bedrock Runtime health check failed: {e}")

        # Check Bedrock Agent Runtime (Knowledge Base)
        try:
            # Verify client is initialized
            if self.bedrock_agent_runtime:
                status['bedrock_agent_runtime'] = True
        except Exception as e:
            status['errors'].append(f"Bedrock Agent Runtime unavailable: {e}")
            logger.warning(f"Bedrock Agent Runtime health check failed: {e}")

        # Check Knowledge Base configuration
        if MaestroConfig.BEDROCK_KB_ID:
            status['knowledge_base_configured'] = True
            status['knowledge_base_id'] = MaestroConfig.BEDROCK_KB_ID
        else:
            status['errors'].append("BEDROCK_KB_ID not configured")

        # Overall health
        status['healthy'] = (
            status['bedrock_runtime'] and
            status['bedrock_agent_runtime'] and
            status['knowledge_base_configured']
        )

        if status['healthy']:
            logger.info("Bedrock health check: HEALTHY")
        else:
            logger.warning(f"Bedrock health check: UNHEALTHY - {status['errors']}")

        return status
