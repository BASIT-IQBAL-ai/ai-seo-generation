"""OpenAI LLM service for content generation."""

import asyncio
import json
import logging
from typing import Any, Optional, Type, TypeVar

from openai import AsyncOpenAI, APIError, RateLimitError
from pydantic import BaseModel

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Error from LLM service."""

    pass


class LLMService:
    """Service for interacting with OpenAI's LLM."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o",
        temperature: float = 0.7,
        max_retries: int = 3,
    ):
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model
        self.temperature = temperature
        self.max_retries = max_retries

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Generate text completion.

        Args:
            prompt: User prompt
            system_prompt: Optional system message
            temperature: Override default temperature
            max_tokens: Maximum tokens in response

        Returns:
            Generated text

        Raises:
            LLMError: If generation fails
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        last_error: Optional[Exception] = None

        for attempt in range(self.max_retries):
            try:
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature or self.temperature,
                    max_tokens=max_tokens,
                )
                return response.choices[0].message.content or ""

            except RateLimitError as e:
                last_error = e
                logger.warning(
                    f"OpenAI rate limited (attempt {attempt + 1}/{self.max_retries})"
                )
                await asyncio.sleep(2**attempt * 2)

            except APIError as e:
                if e.status_code and e.status_code >= 500:
                    last_error = e
                    logger.warning(
                        f"OpenAI server error (attempt {attempt + 1}/{self.max_retries})"
                    )
                    await asyncio.sleep(2**attempt)
                else:
                    raise LLMError(f"OpenAI API error: {str(e)}") from e

            except Exception as e:
                raise LLMError(f"Unexpected error: {str(e)}") from e

        raise LLMError(f"Max retries exceeded: {last_error}")

    async def generate_structured(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> T:
        """
        Generate structured output that conforms to a Pydantic model.

        Args:
            prompt: User prompt
            response_model: Pydantic model class for the response
            system_prompt: Optional system message
            temperature: Override default temperature

        Returns:
            Instance of response_model

        Raises:
            LLMError: If generation or parsing fails
        """
        schema = response_model.model_json_schema()
        schema_str = json.dumps(schema, indent=2)

        full_system_prompt = f"""You are a helpful assistant that responds in JSON format.
Your response must be valid JSON that conforms to this schema:

{schema_str}

{system_prompt or ''}

Important: Respond ONLY with valid JSON. No additional text or markdown."""

        messages = [
            {"role": "system", "content": full_system_prompt},
            {"role": "user", "content": prompt},
        ]

        last_error: Optional[Exception] = None

        for attempt in range(self.max_retries):
            try:
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature or self.temperature,
                    response_format={"type": "json_object"},
                )

                content = response.choices[0].message.content or "{}"

                # Parse and validate with Pydantic
                return response_model.model_validate_json(content)

            except RateLimitError as e:
                last_error = e
                logger.warning(
                    f"OpenAI rate limited (attempt {attempt + 1}/{self.max_retries})"
                )
                await asyncio.sleep(2**attempt * 2)

            except APIError as e:
                if e.status_code and e.status_code >= 500:
                    last_error = e
                    await asyncio.sleep(2**attempt)
                else:
                    raise LLMError(f"OpenAI API error: {str(e)}") from e

            except json.JSONDecodeError as e:
                last_error = e
                logger.warning(f"JSON parse error (attempt {attempt + 1}): {e}")
                await asyncio.sleep(1)

            except Exception as e:
                raise LLMError(f"Unexpected error: {str(e)}") from e

        raise LLMError(f"Max retries exceeded: {last_error}")

    async def generate_long_content(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        target_words: int = 1500,
    ) -> str:
        """
        Generate long-form content with multiple continuations if needed.

        Args:
            prompt: User prompt
            system_prompt: Optional system message
            target_words: Target word count

        Returns:
            Generated content

        Raises:
            LLMError: If generation fails
        """
        # Estimate tokens (roughly 0.75 words per token)
        estimated_tokens = int(target_words / 0.75)
        max_tokens = min(estimated_tokens + 500, 4096)  # GPT-4 context limit

        content = await self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=self.temperature,
            max_tokens=max_tokens,
        )

        # Check if we need to continue
        word_count = len(content.split())
        if word_count < target_words * 0.8:
            continuation_prompt = f"""Continue the following article. Pick up exactly where it left off.
Do not repeat any content. Continue naturally until the article is complete.

Current content:
{content}

Continue writing:"""

            continuation = await self.generate(
                prompt=continuation_prompt,
                system_prompt=system_prompt,
                max_tokens=max_tokens,
            )
            content += "\n\n" + continuation

        return content


class MockLLMService(LLMService):
    """Mock LLM service for testing without API calls."""

    def __init__(self, **kwargs):
        # Don't call parent __init__ to avoid creating real client
        self.model = kwargs.get("model", "gpt-4o-mock")
        self.temperature = kwargs.get("temperature", 0.7)
        self.max_retries = kwargs.get("max_retries", 3)

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Return mock generated content."""
        return f"Mock generated content for prompt: {prompt[:100]}..."

    async def generate_structured(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> T:
        """Return mock structured response."""
        # Create a minimal valid instance of the model
        return self._create_mock_instance(response_model)

    def _create_mock_instance(self, model: Type[T]) -> T:
        """Create a mock instance of a Pydantic model."""
        schema = model.model_json_schema()
        mock_data = self._generate_mock_data(schema)
        return model.model_validate(mock_data)

    def _generate_mock_data(self, schema: dict[str, Any]) -> Any:
        """Generate mock data from JSON schema."""
        if schema.get("type") == "object":
            result = {}
            properties = schema.get("properties", {})
            required = schema.get("required", [])

            for prop, prop_schema in properties.items():
                if prop in required or "default" not in prop_schema:
                    result[prop] = self._generate_mock_data(prop_schema)
            return result

        elif schema.get("type") == "array":
            items_schema = schema.get("items", {})
            return [self._generate_mock_data(items_schema)]

        elif schema.get("type") == "string":
            return "mock_string"

        elif schema.get("type") == "integer":
            return 1

        elif schema.get("type") == "number":
            return 1.0

        elif schema.get("type") == "boolean":
            return True

        return None
