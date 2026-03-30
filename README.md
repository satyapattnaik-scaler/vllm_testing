# vLLM Configuration & Testing Guide

This guide covers various vLLM configurations and how to test them on RunPod.

## Architecture

```
┌─────────────────────┐         ┌─────────────────────────────┐
│   LOCAL MACHINE     │         │         RUNPOD              │
│                     │         │                             │
│  Gradio App         │  HTTP   │  vLLM Server                │
│  (localhost:7860)   │ ──────> │  (xxx-8000.proxy.runpod.net)│
│                     │         │                             │
│  - Chat UI          │         │  - GPU Inference            │
│  - Config testing   │         │  - Model serving            │
└─────────────────────┘         └─────────────────────────────┘
```

- **vLLM Server**: Runs on RunPod with GPU
- **Gradio App**: Runs locally on your machine, connects to remote vLLM

## Prerequisites

- RunPod account with GPU access
- Python 3.10+
- [uv](https://docs.astral.sh/uv/) package manager
- vLLM installed

## vLLM Server Configurations

### Basic Server Launch

```bash
python -m vllm.entrypoints.openai.api_server \
    --model Qwen/Qwen2.5-7B-Instruct \
    --host 0.0.0.0 \
    --port 8000
```

### Common Configuration Options

| Parameter | Description | Example |
|-----------|-------------|---------|
| `--model` | Model name or path | `Qwen/Qwen2.5-7B-Instruct` |
| `--tensor-parallel-size` | Number of GPUs for tensor parallelism | `2` |
| `--gpu-memory-utilization` | Fraction of GPU memory to use | `0.9` |
| `--max-model-len` | Maximum context length | `4096` |
| `--dtype` | Data type | `auto`, `half`, `float16`, `bfloat16` |

### Memory-Optimized Configuration

For limited GPU memory:

```bash
python -m vllm.entrypoints.openai.api_server \
    --model Qwen/Qwen2.5-7B-Instruct \
    --host 0.0.0.0 \
    --port 8000 \
    --gpu-memory-utilization 0.85 \
    --max-model-len 2048 \
    --dtype half
```

### High-Throughput Configuration

For maximum throughput:

```bash
python -m vllm.entrypoints.openai.api_server \
    --model Qwen/Qwen2.5-7B-Instruct \
    --host 0.0.0.0 \
    --port 8000 \
    --tensor-parallel-size 2 \
    --max-num-seqs 256 \
    --max-num-batched-tokens 8192
```

## RunPod Setup

### 1. Create a Pod

1. Go to RunPod dashboard
2. Select a GPU (A100, H100, or RTX 4090 recommended)
3. Choose a template with CUDA support

### 2. Install vLLM on RunPod

```bash
# On RunPod - Install vLLM
uv pip install vllm
```

### Local Setup (for Gradio app)

```bash
# On your local machine - Install uv if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install Gradio app dependencies
cd vllm-testing
uv sync
```

### 3. Set Environment Variables

```bash
export HUGGING_FACE_HUB_TOKEN="your_hf_token"
export VLLM_HOST="0.0.0.0"
export VLLM_PORT="8000"
```

### 4. Start the Server

```bash
python -m vllm.entrypoints.openai.api_server \
    --model Qwen/Qwen2.5-7B-Instruct \
    --host $VLLM_HOST \
    --port $VLLM_PORT
```

## Testing the API

### Using curl

```bash
curl http://localhost:8000/v1/completions \
    -H "Content-Type: application/json" \
    -d '{
        "model": "Qwen/Qwen2.5-7B-Instruct",
        "prompt": "Hello, how are you?",
        "max_tokens": 100,
        "temperature": 0.7
    }'
```

### Using Python

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="not-needed"
)

response = client.completions.create(
    model="Qwen/Qwen2.5-7B-Instruct",
    prompt="Hello, how are you?",
    max_tokens=100
)
print(response.choices[0].text)
```

## Performance Tuning Tips

1. **GPU Memory**: Set `--gpu-memory-utilization` between 0.8-0.95
2. **Batch Size**: Increase `--max-num-batched-tokens` for higher throughput
3. **Tensor Parallelism**: Use multiple GPUs with `--tensor-parallel-size`
4. **Context Length**: Reduce `--max-model-len` if memory is limited

## Troubleshooting

### Out of Memory

- Reduce `--gpu-memory-utilization`
- Reduce `--max-model-len`

### Slow Inference

- Increase batch size
- Use tensor parallelism
- Enable continuous batching (default in vLLM)

### Connection Refused

- Check if server is running
- Verify host and port settings
- Check firewall rules on RunPod

## Files in This Directory

- `README.md` - This documentation
- `gradio_vllm_app.py` - Gradio app for testing vLLM
- `GRAFANA_SETUP.md` - Guide for connecting to Grafana monitoring
- `pyproject.toml` - Project dependencies (managed by uv)

## Running the Gradio App (Locally)

The Gradio app runs on your **local machine** and connects to vLLM on **RunPod**.

### Step 1: Start vLLM on RunPod

SSH into your RunPod and start vLLM:

```bash
# On RunPod
python -m vllm.entrypoints.openai.api_server \
    --model Qwen/Qwen2.5-7B-Instruct \
    --host 0.0.0.0 \
    --port 8000
```

Note your RunPod proxy URL: `https://{POD_ID}-8000.proxy.runpod.net`

### Step 2: Run Gradio Locally

```bash
# On your local machine
cd vllm-testing

# Install dependencies
uv sync

# Run the app with your RunPod URL
VLLM_BASE_URL="https://your-pod-id-8000.proxy.runpod.net" uv run python gradio_vllm_app.py
```

Open `http://localhost:7860` in your browser to access the testing interface.
