# LLM Provider Guide

AIPPro now supports multiple LLM providers! You can choose from OpenAI, Groq, Anthropic, or Ollama (local) as your language model provider.

## Quick Setup

1. **Choose your provider** by setting the `LLM_PROVIDER` environment variable:
   ```bash
   export LLM_PROVIDER=openai  # or groq, anthropic, ollama
   ```

2. **Set your model**:
   ```bash
   export LLM_MODEL=gpt-4  # or your preferred model
   ```

3. **Add your API key** (if using cloud providers):
   ```bash
   export OPENAI_API_KEY=your_key_here      # For OpenAI
   export GROQ_API_KEY=your_key_here        # For Groq  
   export ANTHROPIC_API_KEY=your_key_here   # For Anthropic
   ```

4. **Install provider dependencies** (if not already installed):
   ```bash
   pip install groq        # For Groq
   pip install anthropic   # For Anthropic
   pip install ollama      # For Ollama
   ```

## Supported Providers

### OpenAI (Default)
- **Models**: `gpt-4`, `gpt-4-turbo`, `gpt-3.5-turbo`
- **Setup**: 
  ```bash
  export LLM_PROVIDER=openai
  export LLM_MODEL=gpt-4
  export OPENAI_API_KEY=your_key_here
  ```

### Groq (Fast inference)
- **Models**: `mixtral-8x7b-32768`, `llama2-70b-4096`, `gemma-7b-it`
- **Setup**:
  ```bash
  export LLM_PROVIDER=groq
  export LLM_MODEL=mixtral-8x7b-32768
  export GROQ_API_KEY=your_key_here
  ```

### Anthropic Claude
- **Models**: `claude-3-opus-20240229`, `claude-3-sonnet-20240229`, `claude-3-haiku-20240307`
- **Setup**:
  ```bash
  export LLM_PROVIDER=anthropic
  export LLM_MODEL=claude-3-opus-20240229
  export ANTHROPIC_API_KEY=your_key_here
  ```

### Ollama (Local/Self-hosted)
- **Models**: `llama2`, `mistral`, `codellama`, `phi`, `gemma`
- **Setup**:
  ```bash
  # First, install and start Ollama locally
  curl -fsSL https://ollama.com/install.sh | sh
  ollama serve
  ollama pull llama2  # Download your preferred model
  
  # Then configure AIPPro
  export LLM_PROVIDER=ollama
  export LLM_MODEL=llama2
  export OLLAMA_BASE_URL=http://localhost:11434  # Default Ollama URL
  ```

## Configuration Options

### Environment Variables
```bash
# Provider selection
LLM_PROVIDER=openai          # openai, groq, anthropic, ollama
LLM_MODEL=gpt-4             # Provider-specific model name
LLM_TEMPERATURE=0.7         # Response creativity (0.0-1.0)
LLM_TIMEOUT=30              # Request timeout in seconds

# Token limits (optional)
LLM_MAX_TOKENS_QUESTIONS=500
LLM_MAX_TOKENS_FOLLOWUP=100
LLM_MAX_TOKENS_GRADE=10
LLM_MAX_TOKENS_COMMENT=100
```

### .env File
Copy `.env.example` to `.env` and configure your preferred provider:

```env
# Choose your LLM provider
LLM_PROVIDER=openai
LLM_MODEL=gpt-4

# Add the appropriate API key
OPENAI_API_KEY=your_openai_key_here
# GROQ_API_KEY=your_groq_key_here
# ANTHROPIC_API_KEY=your_anthropic_key_here
# OLLAMA_BASE_URL=http://localhost:11434

# Optional: Adjust model parameters
LLM_TEMPERATURE=0.7
LLM_TIMEOUT=30
```

## Testing Your Setup

Run the test script to verify your configuration:

```bash
python system/llm_providers/test_llm_providers.py
```

This will:
- Test all available providers
- Show which dependencies are missing
- Validate your current configuration
- Provide troubleshooting information

## Migration from OpenAI-only

If you're upgrading from the OpenAI-only version:

1. **Your existing configuration will continue to work** - the system maintains backward compatibility
2. **Optional**: Update your `.env` file to use the new generic names:
   - `AIPPRO_OPENAI_MODEL` → `LLM_MODEL`
   - `OPENAI_MAX_TOKENS_*` → `LLM_MAX_TOKENS_*`
3. **No code changes required** - the interview system automatically uses the new provider system

## Provider Comparison

| Provider | Pros | Cons | Best For |
|----------|------|------|----------|
| **OpenAI** | High quality, reliable | Expensive, rate limits | Production, quality-critical |
| **Groq** | Very fast inference | Limited model selection | Speed-critical applications |
| **Anthropic** | Good reasoning, safety | Newer API, fewer models | Complex reasoning tasks |
| **Ollama** | Free, private, offline | Requires local setup, slower | Privacy, development, cost savings |

## Troubleshooting

### Common Issues

1. **"Module not found" error**:
   ```bash
   pip install <provider_name>  # e.g., pip install groq
   ```

2. **"API key not provided" error**:
   - Check your environment variables
   - Ensure the correct API key variable is set for your provider

3. **"Connection error" with Ollama**:
   - Make sure Ollama is running: `ollama serve`
   - Check the base URL: `OLLAMA_BASE_URL=http://localhost:11434`
   - Verify the model is downloaded: `ollama list`

4. **Rate limiting**:
   - Reduce request frequency
   - Use a different provider (Ollama has no rate limits)
   - Upgrade your API plan

### Getting Help

1. **Check the logs** - the system provides detailed error messages
2. **Run the test script** - `python system/llm_providers/test_llm_providers.py`
3. **Verify your API keys** - make sure they're valid and have sufficient credits
4. **Check provider status** - some providers may have outages

## Advanced Usage

### Custom Provider Configuration

You can programmatically create provider configurations:

```python
from system.llm_provider import LLMConfig, LLMProviderFactory, LLMProvider

# Create custom config
config = LLMConfig(
    provider=LLMProvider.GROQ,
    model="mixtral-8x7b-32768",
    api_key="your_key",
    temperature=0.5,
    max_tokens=500
)

# Create provider instance
llm_client = LLMProviderFactory.create(config)

# Use it for chat completion
response = llm_client.chat_completion(
    messages=[{"role": "user", "content": "Hello!"}]
)
```

### Provider-Specific Features

Each provider may have unique features accessible through kwargs:

```python
# OpenAI specific
response = llm_client.chat_completion(
    messages=messages,
    response_format={"type": "json_object"}  # OpenAI structured output
)

# Anthropic specific  
response = llm_client.chat_completion(
    messages=messages,
    stop_sequences=["Human:", "Assistant:"]  # Anthropic stop sequences
)

# Ollama specific
response = llm_client.chat_completion(
    messages=messages,
    options={"num_predict": 100, "temperature": 0.8}  # Ollama options
)
```