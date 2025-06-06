# system/llm_provider.py

import logging
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, ClassVar, Optional, Union

# Import provider-specific libraries conditionally
try:
    import openai
except ImportError:
    openai = None

try:
    from groq import Groq
except ImportError:
    Groq = None

try:
    import anthropic
except ImportError:
    anthropic = None

try:
    import ollama
except ImportError:
    ollama = None


class LLMProvider(str, Enum):
    """Supported LLM providers"""

    OPENAI = "openai"
    GROQ = "groq"
    ANTHROPIC = "anthropic"
    OLLAMA = "ollama"
    OPENROUTER = "openrouter"


@dataclass
class LLMConfig:
    """Configuration for LLM providers"""

    provider: LLMProvider
    model: str
    api_key: Optional[str] = None
    base_url: Optional[str] = None  # For Ollama or custom endpoints
    temperature: float = 0.7
    max_tokens: Optional[int] = None
    timeout: int = 30

    @classmethod
    def from_env(cls) -> "LLMConfig":
        """Create config from environment variables"""
        provider = LLMProvider(os.getenv("LLM_PROVIDER", "openai").lower())

        # Provider-specific configurations
        if provider == LLMProvider.OPENAI:
            return cls(
                provider=provider,
                model=os.getenv("LLM_MODEL", "gpt-4"),
                api_key=os.getenv("OPENAI_API_KEY"),
                temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
                timeout=int(os.getenv("LLM_TIMEOUT", "30")),
            )
        elif provider == LLMProvider.GROQ:
            return cls(
                provider=provider,
                model=os.getenv("LLM_MODEL", "mixtral-8x7b-32768"),
                api_key=os.getenv("GROQ_API_KEY"),
                temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
                timeout=int(os.getenv("LLM_TIMEOUT", "30")),
            )
        elif provider == LLMProvider.ANTHROPIC:
            return cls(
                provider=provider,
                model=os.getenv("LLM_MODEL", "claude-3-opus-20240229"),
                api_key=os.getenv("ANTHROPIC_API_KEY"),
                temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
                timeout=int(os.getenv("LLM_TIMEOUT", "30")),
            )
        elif provider == LLMProvider.OLLAMA:
            return cls(
                provider=provider,
                model=os.getenv("LLM_MODEL", "llama2"),
                base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
                temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
                timeout=int(os.getenv("LLM_TIMEOUT", "30")),
            )
        elif provider == LLMProvider.OPENROUTER:
            return cls(
                provider=provider,
                model=os.getenv("LLM_MODEL", "deepseek/deepseek-r1-0528:free"),
                api_key=os.getenv("OPENROUTER_API_KEY"),
                base_url="https://openrouter.ai/api/v1",
                temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
                timeout=int(os.getenv("LLM_TIMEOUT", "30")),
            )
        else:
            raise ValueError(f"Unsupported provider: {provider}")


@dataclass
class LLMResponse:
    """Standardized response from LLM providers"""

    content: str
    model: str
    provider: str
    usage: Optional[dict[str, int]] = None
    finish_reason: Optional[str] = None


class BaseLLMProvider(ABC):
    """Abstract base class for LLM providers"""

    def __init__(self, config: LLMConfig, logger: Optional[logging.Logger] = None):
        self.config = config
        self.logger = logger or logging.getLogger(__name__)
        self._validate_dependencies()
        self._initialize_client()

    @abstractmethod
    def _validate_dependencies(self):
        """Validate that required dependencies are installed"""
        pass

    @abstractmethod
    def _initialize_client(self):
        """Initialize the provider-specific client"""
        pass

    @abstractmethod
    def chat_completion(
        self,
        messages: list[dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        **kwargs,
    ) -> LLMResponse:
        """Generate chat completion"""
        pass

    def _format_messages(self, messages: list[dict[str, str]]) -> list[dict[str, str]]:
        """Format messages for the provider (can be overridden)"""
        return messages


class OpenAIProvider(BaseLLMProvider):
    """OpenAI provider implementation"""

    def _validate_dependencies(self):
        if openai is None:
            raise ImportError("OpenAI library not installed. Run: pip install openai")
        if not self.config.api_key:
            raise ValueError("OpenAI API key not provided")

    def _initialize_client(self):
        self.client = openai.OpenAI(
            api_key=self.config.api_key, timeout=self.config.timeout
        )

    def chat_completion(
        self,
        messages: list[dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        **kwargs,
    ) -> LLMResponse:
        try:
            response = self.client.chat.completions.create(
                model=self.config.model,
                messages=messages,
                max_tokens=max_tokens or self.config.max_tokens,
                temperature=temperature or self.config.temperature,
                **kwargs,
            )

            return LLMResponse(
                content=response.choices[0].message.content.strip(),
                model=response.model,
                provider="openai",
                usage={
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                }
                if response.usage
                else None,
                finish_reason=response.choices[0].finish_reason,
            )
        except Exception as e:
            self.logger.error(f"OpenAI API error: {e}")
            raise


class GroqProvider(BaseLLMProvider):
    """Groq provider implementation"""

    def _validate_dependencies(self):
        if Groq is None:
            raise ImportError("Groq library not installed. Run: pip install groq")
        if not self.config.api_key:
            raise ValueError("Groq API key not provided")

    def _initialize_client(self):
        self.client = Groq(api_key=self.config.api_key, timeout=self.config.timeout)

    def chat_completion(
        self,
        messages: list[dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        **kwargs,
    ) -> LLMResponse:
        try:
            response = self.client.chat.completions.create(
                model=self.config.model,
                messages=messages,
                max_tokens=max_tokens or self.config.max_tokens,
                temperature=temperature or self.config.temperature,
                **kwargs,
            )

            return LLMResponse(
                content=response.choices[0].message.content.strip(),
                model=response.model,
                provider="groq",
                usage={
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                }
                if response.usage
                else None,
                finish_reason=response.choices[0].finish_reason,
            )
        except Exception as e:
            self.logger.error(f"Groq API error: {e}")
            raise


class AnthropicProvider(BaseLLMProvider):
    """Anthropic provider implementation"""

    def _validate_dependencies(self):
        if anthropic is None:
            raise ImportError(
                "Anthropic library not installed. Run: pip install anthropic"
            )
        if not self.config.api_key:
            raise ValueError("Anthropic API key not provided")

    def _initialize_client(self):
        self.client = anthropic.Anthropic(
            api_key=self.config.api_key, timeout=self.config.timeout
        )

    def _format_messages(self, messages: list[dict[str, str]]) -> tuple:
        """Convert OpenAI format to Anthropic format"""
        system_message = ""
        conversation = []

        for msg in messages:
            if msg["role"] == "system":
                system_message = msg["content"]
            else:
                conversation.append({"role": msg["role"], "content": msg["content"]})

        return system_message, conversation

    def chat_completion(
        self,
        messages: list[dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        **kwargs,
    ) -> LLMResponse:
        try:
            system_message, conversation = self._format_messages(messages)

            response = self.client.messages.create(
                model=self.config.model,
                system=system_message if system_message else None,
                messages=conversation,
                max_tokens=max_tokens or self.config.max_tokens or 1000,
                temperature=temperature or self.config.temperature,
                **kwargs,
            )

            return LLMResponse(
                content=response.content[0].text.strip(),
                model=response.model,
                provider="anthropic",
                usage={
                    "prompt_tokens": response.usage.input_tokens,
                    "completion_tokens": response.usage.output_tokens,
                    "total_tokens": response.usage.input_tokens
                    + response.usage.output_tokens,
                }
                if hasattr(response, "usage")
                else None,
                finish_reason=response.stop_reason,
            )
        except Exception as e:
            self.logger.error(f"Anthropic API error: {e}")
            raise


class OllamaProvider(BaseLLMProvider):
    """Ollama provider implementation"""

    def _validate_dependencies(self):
        if ollama is None:
            raise ImportError("Ollama library not installed. Run: pip install ollama")

    def _initialize_client(self):
        self.client = ollama.Client(host=self.config.base_url)

    def chat_completion(
        self,
        messages: list[dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        **kwargs,
    ) -> LLMResponse:
        try:
            # Ollama expects a different format
            response = self.client.chat(
                model=self.config.model,
                messages=messages,
                options={
                    "temperature": temperature or self.config.temperature,
                    "num_predict": max_tokens or self.config.max_tokens or -1,
                    **kwargs.get("options", {}),
                },
            )

            return LLMResponse(
                content=response["message"]["content"].strip(),
                model=response["model"],
                provider="ollama",
                usage={
                    "prompt_tokens": response.get("prompt_eval_count", 0),
                    "completion_tokens": response.get("eval_count", 0),
                    "total_tokens": response.get("prompt_eval_count", 0)
                    + response.get("eval_count", 0),
                }
                if "eval_count" in response
                else None,
                finish_reason="stop",
            )
        except Exception as e:
            self.logger.error(f"Ollama API error: {e}")
            raise


class OpenRouterProvider(BaseLLMProvider):
    """OpenRouter provider implementation using OpenAI-compatible API"""

    def _validate_dependencies(self):
        if openai is None:
            raise ImportError("OpenAI library not installed. Run: pip install openai")
        if not self.config.api_key:
            raise ValueError("OpenRouter API key not provided")

    def _initialize_client(self):
        # Create custom headers for OpenRouter
        self.headers = {
            "HTTP-Referer": os.getenv("OPENROUTER_APP_URL", "http://localhost:3000"),
            "X-Title": os.getenv("OPENROUTER_APP_NAME", "AIPPRO"),
        }

        self.client = openai.OpenAI(
            api_key=self.config.api_key,
            base_url=self.config.base_url,
            timeout=self.config.timeout,
            default_headers=self.headers,
        )

    def chat_completion(
        self,
        messages: list[dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        **kwargs,
    ) -> LLMResponse:
        try:
            response = self.client.chat.completions.create(
                model=self.config.model,
                messages=messages,
                max_tokens=max_tokens or self.config.max_tokens,
                temperature=temperature or self.config.temperature,
                **kwargs,
            )

            return LLMResponse(
                content=response.choices[0].message.content.strip(),
                model=response.model,
                provider="openrouter",
                usage={
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                }
                if response.usage
                else None,
                finish_reason=response.choices[0].finish_reason,
            )
        except Exception as e:
            self.logger.error(f"OpenRouter API error: {e}")
            raise


class LLMProviderFactory:
    """Factory to create LLM provider instances"""

    _providers: ClassVar[dict[LLMProvider, type[BaseLLMProvider]]] = {
        LLMProvider.OPENAI: OpenAIProvider,
        LLMProvider.GROQ: GroqProvider,
        LLMProvider.ANTHROPIC: AnthropicProvider,
        LLMProvider.OLLAMA: OllamaProvider,
        LLMProvider.OPENROUTER: OpenRouterProvider,
    }

    @classmethod
    def create(
        cls, config: LLMConfig, logger: Optional[logging.Logger] = None
    ) -> BaseLLMProvider:
        """Create an LLM provider instance"""
        provider_class = cls._providers.get(config.provider)
        if not provider_class:
            raise ValueError(f"Unsupported provider: {config.provider}")

        return provider_class(config, logger)

    @classmethod
    def create_from_env(
        cls, logger: Optional[logging.Logger] = None
    ) -> BaseLLMProvider:
        """Create an LLM provider from environment variables"""
        config = LLMConfig.from_env()
        return cls.create(config, logger)


# Convenience function for backward compatibility
def get_llm_client(
    provider: Optional[str] = None, logger: Optional[logging.Logger] = None
) -> BaseLLMProvider:
    """Get an LLM client instance"""
    if provider:
        os.environ["LLM_PROVIDER"] = provider

    return LLMProviderFactory.create_from_env(logger)
