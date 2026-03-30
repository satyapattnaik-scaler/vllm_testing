"""
Gradio App for Testing vLLM on RunPod

This app runs LOCALLY and connects to a REMOTE vLLM server on RunPod.

Architecture:
    [Local Machine]              [RunPod]
    Gradio App (localhost:7860) --> vLLM Server (https://xxx-8000.proxy.runpod.net)

Usage:
    VLLM_BASE_URL="https://your-pod-id-8000.proxy.runpod.net" uv run python gradio_vllm_app.py
"""

import gradio as gr
import requests
import json
import os

# Configuration - Set VLLM_BASE_URL to your RunPod endpoint
# Example: https://abc123xyz-8000.proxy.runpod.net
VLLM_BASE_URL = os.getenv("VLLM_BASE_URL", "")  # Must be set to RunPod URL
DEFAULT_MODEL = os.getenv("VLLM_MODEL", "meta-llama/Llama-2-7b-chat-hf")


def get_available_models(base_url: str) -> list:
    """Fetch available models from vLLM server."""
    try:
        response = requests.get(f"{base_url}/v1/models", timeout=10)
        if response.status_code == 200:
            data = response.json()
            return [model["id"] for model in data.get("data", [])]
    except Exception as e:
        print(f"Error fetching models: {e}")
    return [DEFAULT_MODEL]


def chat_completion(
    message: str,
    history: list,
    base_url: str,
    model: str,
    max_tokens: int,
    temperature: float,
    top_p: float,
    system_prompt: str,
) -> str:
    """Send chat completion request to vLLM server."""

    # Build messages list
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})

    # Add history
    for user_msg, assistant_msg in history:
        messages.append({"role": "user", "content": user_msg})
        if assistant_msg:
            messages.append({"role": "assistant", "content": assistant_msg})

    # Add current message
    messages.append({"role": "user", "content": message})

    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "top_p": top_p,
        "stream": False,
    }

    try:
        response = requests.post(
            f"{base_url}/v1/chat/completions",
            headers={"Content-Type": "application/json"},
            json=payload,
            timeout=120,
        )

        if response.status_code == 200:
            data = response.json()
            return data["choices"][0]["message"]["content"]
        else:
            return f"Error: {response.status_code} - {response.text}"

    except requests.exceptions.ConnectionError:
        return f"Connection Error: Cannot connect to {base_url}. Is the vLLM server running?"
    except requests.exceptions.Timeout:
        return "Error: Request timed out. The model might be loading or the server is overloaded."
    except Exception as e:
        return f"Error: {str(e)}"


def text_completion(
    prompt: str,
    base_url: str,
    model: str,
    max_tokens: int,
    temperature: float,
    top_p: float,
) -> str:
    """Send text completion request to vLLM server."""

    payload = {
        "model": model,
        "prompt": prompt,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "top_p": top_p,
    }

    try:
        response = requests.post(
            f"{base_url}/v1/completions",
            headers={"Content-Type": "application/json"},
            json=payload,
            timeout=120,
        )

        if response.status_code == 200:
            data = response.json()
            return data["choices"][0]["text"]
        else:
            return f"Error: {response.status_code} - {response.text}"

    except requests.exceptions.ConnectionError:
        return f"Connection Error: Cannot connect to {base_url}. Is the vLLM server running?"
    except requests.exceptions.Timeout:
        return "Error: Request timed out. The model might be loading or the server is overloaded."
    except Exception as e:
        return f"Error: {str(e)}"


def check_server_health(base_url: str) -> str:
    """Check if vLLM server is healthy."""
    try:
        response = requests.get(f"{base_url}/health", timeout=5)
        if response.status_code == 200:
            return "Server is healthy"
        return f"Server returned status: {response.status_code}"
    except requests.exceptions.ConnectionError:
        return "Cannot connect to server"
    except Exception as e:
        return f"Error: {str(e)}"


def get_server_info(base_url: str) -> str:
    """Get server information including loaded models."""
    try:
        models_response = requests.get(f"{base_url}/v1/models", timeout=10)
        if models_response.status_code == 200:
            models = models_response.json()
            model_list = [m["id"] for m in models.get("data", [])]
            return f"Loaded models: {', '.join(model_list)}"
        return "Could not fetch server info"
    except Exception as e:
        return f"Error: {str(e)}"


# Build Gradio Interface
with gr.Blocks(title="vLLM Testing Interface", theme=gr.themes.Soft()) as demo:
    gr.Markdown("# vLLM Testing Interface")
    gr.Markdown("Test your vLLM deployment on RunPod with this interface.")

    with gr.Row():
        with gr.Column(scale=1):
            # Server Configuration
            gr.Markdown("### Server Configuration")
            base_url_input = gr.Textbox(
                label="vLLM Server URL (RunPod)",
                value=VLLM_BASE_URL,
                placeholder="https://your-pod-id-8000.proxy.runpod.net",
                info="Enter your RunPod vLLM endpoint URL",
            )
            model_input = gr.Textbox(
                label="Model Name",
                value=DEFAULT_MODEL,
                placeholder="meta-llama/Llama-2-7b-chat-hf",
            )

            # Server Status
            with gr.Row():
                health_btn = gr.Button("Check Health", size="sm")
                info_btn = gr.Button("Get Info", size="sm")
            status_output = gr.Textbox(label="Server Status", interactive=False)

            # Generation Parameters
            gr.Markdown("### Generation Parameters")
            max_tokens = gr.Slider(
                minimum=1,
                maximum=4096,
                value=512,
                step=1,
                label="Max Tokens",
            )
            temperature = gr.Slider(
                minimum=0.0,
                maximum=2.0,
                value=0.7,
                step=0.1,
                label="Temperature",
            )
            top_p = gr.Slider(
                minimum=0.0,
                maximum=1.0,
                value=0.95,
                step=0.05,
                label="Top P",
            )

    with gr.Tabs():
        # Chat Completion Tab
        with gr.TabItem("Chat Completion"):
            system_prompt = gr.Textbox(
                label="System Prompt (optional)",
                placeholder="You are a helpful assistant.",
                lines=2,
            )
            chatbot = gr.Chatbot(label="Chat", height=400)
            chat_input = gr.Textbox(
                label="Message",
                placeholder="Type your message here...",
                lines=2,
            )
            with gr.Row():
                chat_submit = gr.Button("Send", variant="primary")
                chat_clear = gr.Button("Clear")

            def respond(message, history, base_url, model, max_tok, temp, top_p_val, sys_prompt):
                response = chat_completion(
                    message, history, base_url, model, max_tok, temp, top_p_val, sys_prompt
                )
                history.append((message, response))
                return "", history

            chat_submit.click(
                respond,
                inputs=[chat_input, chatbot, base_url_input, model_input, max_tokens, temperature, top_p, system_prompt],
                outputs=[chat_input, chatbot],
            )
            chat_input.submit(
                respond,
                inputs=[chat_input, chatbot, base_url_input, model_input, max_tokens, temperature, top_p, system_prompt],
                outputs=[chat_input, chatbot],
            )
            chat_clear.click(lambda: ([], ""), outputs=[chatbot, chat_input])

        # Text Completion Tab
        with gr.TabItem("Text Completion"):
            prompt_input = gr.Textbox(
                label="Prompt",
                placeholder="Enter your prompt here...",
                lines=5,
            )
            completion_output = gr.Textbox(
                label="Completion",
                lines=10,
                interactive=False,
            )
            with gr.Row():
                completion_submit = gr.Button("Generate", variant="primary")
                completion_clear = gr.Button("Clear")

            completion_submit.click(
                text_completion,
                inputs=[prompt_input, base_url_input, model_input, max_tokens, temperature, top_p],
                outputs=completion_output,
            )
            completion_clear.click(lambda: ("", ""), outputs=[prompt_input, completion_output])

    # Server status buttons
    health_btn.click(check_server_health, inputs=[base_url_input], outputs=[status_output])
    info_btn.click(get_server_info, inputs=[base_url_input], outputs=[status_output])

    # Usage instructions
    gr.Markdown("""
    ---
    ### Usage Instructions

    1. **Set Server URL**: Enter your RunPod vLLM server URL (e.g., `https://xxx-8000.proxy.runpod.net`)
    2. **Set Model Name**: Enter the exact model name loaded on the server
    3. **Check Health**: Verify the server is running
    4. **Start Chatting**: Use the Chat or Text Completion tabs

    ### RunPod URL Format
    - Pod URL: `https://{POD_ID}-{PORT}.proxy.runpod.net`
    - Example: `https://abc123xyz-8000.proxy.runpod.net`
    """)


if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,  # Set to True to create a public link
    )
