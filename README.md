# Voice Agent Tracing with Pipecat + LangSmith

This repo demonstrates how to add full LangSmith observability to a [Pipecat](https://github.com/pipecat-ai/pipecat) voice agent. Every STT transcription, LLM call, TTS synthesis, and per-turn audio snippet shows up as a structured trace in LangSmith — including the WAV audio, attached to the conversation root span.

The walkthrough lives in **`pipecat/demo.ipynb`** and covers two architectures side by side:

- **Method 1 — Classic pipeline:** Whisper (STT) → `gpt-5.4-mini` (LLM) → OpenAI TTS, each emitting its own OTEL span.
- **Method 2 — OpenAI Realtime:** a single WebSocket to `gpt-realtime` handling STT, LLM, and TTS together, emitting `llm_request` / `llm_response` spans.

Both methods feed through the same custom `LangSmithSTTSpanProcessor` so they appear as comparable traces in LangSmith.

## Quick Start

```bash
git clone <repo-url>
cd voice-agents-tracing

uv sync
source .venv/bin/activate
```

(If you don't use `uv`, `python3.13 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt` works too.)

Create a `.env` file at the repo root:

```
OPENAI_API_KEY=sk-...
OTEL_EXPORTER_OTLP_ENDPOINT=https://api.smith.langchain.com/otel
OTEL_EXPORTER_OTLP_HEADERS=x-api-key=lsk_...,Langsmith-Project=pipecat-voice
LANGSMITH_API_KEY=lsk_...
```

Then open `pipecat/demo.ipynb` in Jupyter and run the cells top to bottom.

## Prerequisites

- Python 3.13
- Microphone + speakers (for the live agent in Sections 3 and 4)
- OpenAI API key (with access to `gpt-5.4-mini`, `gpt-realtime`, `gpt-audio-mini`, Whisper, and TTS)
- LangSmith API key

## What's in the Notebook

1. **Setup** — env-var check and shared imports.
2. **The Span Processor** — what `langsmith_processor.py` adds on top of Pipecat's raw OTEL spans (prompt/completion attributes, audio attachments, thread linkage).
3. **Method 1 — Classic Pipeline.** Builds a Pipecat pipeline with separate Whisper, LLM, and TTS services and runs it against your local mic.
4. **Method 2 — OpenAI Realtime.** Same shape, but the three stages collapse into a single Realtime WebSocket service.
5. **Comparing the Two Methods.** An offline, reproducible audio simulation: a simulated user (powered by [`openevals`](https://github.com/langchain-ai/openevals)) drives 10 customer-support scenarios through each pipeline, the full conversation WAV is attached to the LangSmith run, and four judges score each conversation:
   - `conversational_naturalness` (text judge, `gpt-5.4-mini`)
   - `vocal_affect`, `audio_quality`, `user_interrupts` (audio judges, `gpt-audio-mini`)

## Project Structure

```
voice-agents-tracing/
├── pipecat/
│   ├── demo.ipynb                   # Walkthrough notebook (start here)
│   ├── langsmith_processor.py       # Custom OTEL span processor
│   ├── audio_recorder.py            # Full conversation audio capture
│   ├── turn_audio_recorder.py       # Per-turn audio capture
│   ├── create_align_eval_dataset.py # Helper for uploading recordings to a LangSmith dataset
│   └── recordings/                  # Saved WAV files
├── pyproject.toml
├── requirements.txt
└── uv.lock
```

## How It Works

Pipecat emits raw OpenTelemetry spans for each pipeline stage. `langsmith_processor.py` registers a custom `SpanProcessor` that intercepts each span on `on_end()` and enriches it for LangSmith:

- **STT span** → `langsmith.span.kind = "llm"`, transcript copied into `gen_ai.completion.0.content`.
- **LLM span** (classic) → message history flattened into `gen_ai.prompt.{i}.role/content`, response into `gen_ai.completion.0.*`.
- **`llm_request` / `llm_response` span** (Realtime) → mapped to the same `gen_ai.*` shape so both methods render identically in the UI.
- **TTS span** → input text and synthesized audio attached as a base64 WAV.
- **Turn span** → `langsmith.span.kind = "chain"` with the per-turn audio snippet attached.
- **Conversation span** → `chain` root with the full conversation WAV attached and `thread_id = conversation_id` so all turns group under one thread in LangSmith.
