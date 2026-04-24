# Voice Agent Tracing with Pipecat + LangSmith

This repo demonstrates how to add full LangSmith observability to a Pipecat voice agent. Every STT transcription, LLM call, TTS synthesis, and per-turn audio snippet shows up as a structured trace in LangSmith.

## Quick Start

**Open the demo notebook** → `pipecat/demo.ipynb`

It walks through the architecture, shows the key code, runs LangSmith queries, and builds an eval dataset from recorded conversations.

## Prerequisites

- Python 3.13
- Microphone + speakers (for running the agent)
- OpenAI API key
- LangSmith API key

## Setup

```bash
git clone <repo-url>
cd voice-agents-tracing

python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file at the repo root:

```
OPENAI_API_KEY=sk-...
OTEL_EXPORTER_OTLP_ENDPOINT=https://api.smith.langchain.com/otel
OTEL_EXPORTER_OTLP_HEADERS=x-api-key=lsk_...,Langsmith-Project=pipecat-voice
LANGSMITH_API_KEY=lsk_...
```

## Running the Agent

```bash
source .venv/bin/activate
python pipecat/pipecat_langsmith.py
```

Talk for a few turns, then press Ctrl+C. Open LangSmith to see the trace.

## Project Structure

```
voice-agents-tracing/
├── pipecat/
│   ├── demo.ipynb                   # Demo walkthrough notebook
│   ├── pipecat_langsmith.py         # Main entry script
│   ├── langsmith_processor.py       # Custom OTEL span processor
│   ├── audio_recorder.py            # Full conversation audio capture
│   ├── turn_audio_recorder.py       # Per-turn audio capture
│   ├── create_align_eval_dataset.py # Upload recordings to LangSmith eval dataset
│   ├── system_prompt.txt            # Agent system prompt
│   └── recordings/                  # Saved WAV files + labels.json
├── requirements.txt
└── pyproject.toml
```

## How It Works

Pipecat emits raw OpenTelemetry spans for each pipeline stage. `langsmith_processor.py` adds a custom `SpanProcessor` that enriches each span on `on_end()`:

- **STT span** → `langsmith.span.kind = "llm"`, transcript as completion
- **LLM span** → parses `input`/`output` JSON, sets `gen_ai.prompt.*` / `gen_ai.completion.*`
- **TTS span** → synthetic prompt/completion from voice + text
- **Turn span** → aggregates child messages, attaches per-turn WAV as base64
- **Conversation span** → aggregates all messages, attaches full recording, marks as root span
