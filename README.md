# Barista Tutor

A real-time voice AI tutor that teaches you how to become a barista. Powered by LiveKit for voice streaming and SiliconFlow for LLM/TTS/STT.

## Features

- **Voice conversation** with an AI barista instructor while you operate your equipment
- **4 skill levels**: Beginner, Intermediate, Advanced, Master
- **4 equipment types**: Home Brewing, Home Espresso, Semi-Professional, Professional
- Covers espresso extraction, milk steaming, latte art, grinding, water chemistry, troubleshooting, and more
- No login required — open the page, pick your options, and start learning

## Prerequisites

- Python 3.10+
- A [LiveKit Cloud](https://cloud.livekit.io) account (free tier available)
- A [SiliconFlow](https://cloud.siliconflow.cn) API key

## Setup

1. Install Python dependencies:

```bash
cd backend
pip install -r requirements.txt
```

2. Configure `.env` in the project root with your credentials:

```
# LiveKit Cloud
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=your_api_key
LIVEKIT_API_SECRET=your_api_secret

# SiliconFlow API
SILICONFLOW_API_KEY=your_siliconflow_key
SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1
SILICONFLOW_LLM_MODEL=deepseek-ai/DeepSeek-V3
SILICONFLOW_TTS_MODEL=FunAudioLLM/CosyVoice2-0.5B
SILICONFLOW_TTS_VOICE=FunAudioLLM/CosyVoice2-0.5B:alex
SILICONFLOW_STT_MODEL=FunAudioLLM/SenseVoiceSmall
```

## Running

Open two terminals:

**Terminal 1** — Start the voice agent:

```bash
cd backend
python agent.py dev
```

**Terminal 2** — Start the web server:

```bash
cd backend
python server.py
```

Then open **http://localhost:8080** in your browser.

## Usage

1. Select your skill level and equipment type
2. Click **Start Lesson**
3. Allow microphone access when prompted
4. Talk to your AI barista tutor — ask questions, describe what you see, get real-time guidance
5. Click the mic button to mute/unmute, or **End Lesson** to stop

## Project Structure

```
├── .env                   # API keys and config
├── backend/
│   ├── requirements.txt   # Python dependencies
│   ├── agent.py           # LiveKit voice agent
│   ├── server.py          # FastAPI web server
│   └── prompts.py         # Barista knowledge base & system prompts
└── frontend/
    ├── index.html          # Main UI
    ├── style.css           # Styles
    └── app.js              # LiveKit client logic
```

## Architecture Tradeoffs

| Decision | What we chose | Why | What we gave up |
|----------|--------------|-----|-----------------|
| **No database** | All state lives in memory for the duration of a LiveKit session | Zero setup, no migrations, no ops burden. A tutoring conversation is ephemeral by nature — there is nothing to persist. | No lesson history, no progress tracking, no analytics. Adding these later requires introducing a data store. |
| **No authentication** | Guest access only | Removes an entire layer of complexity (user model, sessions, password reset, OAuth). Appropriate for a learning tool where there is no user-generated content to protect. | No way to tie lessons to a returning user, no access control, no usage quotas per user. |
| **SiliconFlow for all AI services** | Single provider for LLM, STT, and TTS | One API key, one billing relationship, one set of rate limits to reason about. The OpenAI-compatible API means the LiveKit plugin works with minimal configuration. | Vendor lock-in on three capabilities at once. SiliconFlow's TTS/STT model selection is narrower than dedicated providers (ElevenLabs, Deepgram). Latency may be higher than providers with regional edge nodes. |
| **LiveKit Cloud (managed)** | Managed WebRTC infrastructure instead of self-hosted | No need to run TURN/STUN servers, handle opeRTC certificate management, or manage media server scaling. Free tier is sufficient for development and small deployments. | Less control over infrastructure. Costs scale with usage on their pricing model. Adds a hard dependency on LiveKit's availability. |
| **Vanilla HTML/CSS/JS frontend** | No build tools, no framework | Instantly loadable — no `npm install`, no webpack, no bundler. Easy for anyone to modify. The UI is simple enough that a framework adds overhead without benefit. | No component model, no reactive state management, no TypeScript. If the UI grows significantly (e.g., adding visual lesson plans, interactive diagrams), a framework would become worthwhile. |
| **System prompt as knowledge base** | All barista knowledge is embedded in the system prompt (`prompts.py`) rather than using RAG | Simple, deterministic, no vector database needed. For a bounded domain like barista training, the knowledge fits comfortably within the LLM context window. | Knowledge updates require code changes and redeployment. Cannot easily incorporate user-uploaded material or large reference documents. At scale, long system prompts consume more tokens per request. |
| **One room per session** | Each learner gets a fresh LiveKit room | Clean isolation — no cross-talk, no state leakage between learners. Simple mental model. | Room creation overhead on every session start (~200-500ms API call). No ability for group lessons or instructor observation without architectural changes. |
| **PCM audio format for TTS** | Raw PCM instead of MP3/Opus | Avoids a Rust-level crash in the LiveKit WebRTC codec layer when decoding MP3 from non-OpenAI TTS providers. PCM is uncompressed and needs no decoder. | Higher bandwidth usage (~48 kB/s for 24kHz 16-bit mono vs ~8 kB/s for Opus). Acceptable on modern connections, but matters on very constrained networks. |

## Scaling to 10,000 Concurrent Sessions

The current architecture is a single-process agent worker and a single-process web server. Here is what would need to change to support 10,000 simultaneous learners.

### 1. Agent Workers — Horizontal Scaling

The single `python agent.py dev` process handles all agent sessions sequentially on one machine. At scale:

- **Run multiple agent worker processes** across many machines. LiveKit's agent dispatch system already supports this — each worker registers with LiveKit Cloud and receives sessions round-robin.
- **Right-size the workers.** Each agent session holds an open LLM/TTS/STT connection and runs VAD inference (Silero) locally. Estimate ~200-500 MB RAM and 0.2-0.5 CPU cores per session. A 16-core/64GB machine can handle roughly 30-80 concurrent sessions, so plan for 125-350 machines.
- **Use container orchestration** (Kubernetes, ECS, or similar) with autoscaling based on active session count. LiveKit provides agent worker metrics for this.
- **Run in production mode** (`python agent.py start` instead of `dev`) to disable hot-reloading and development logging.

### 2. Web Server — Stateless Scaling

The FastAPI server (`server.py`) only serves static files and generates tokens. It holds no state.

- **Run behind a load balancer** (nginx, ALB, or Cloudflare) with multiple uvicorn instances.
- **Serve static files via CDN** (CloudFront, Cloudflare) instead of through FastAPI. This removes most of the server load.
- **The `/api/token` endpoint** is lightweight (one LiveKit API call per request). Even a single instance can handle thousands of requests per second, but multiple replicas behind a load balancer provide redundancy.

### 3. LiveKit Infrastructure

- **LiveKit Cloud** handles WebRTC media routing. Their infrastructure scales automatically, but at 10K sessions you should contact their sales team for a dedicated capacity plan and SLA.
- **Alternatively, self-host LiveKit Server** on a cluster of media servers for full control over capacity and cost. This requires operating TURN servers, configuring Redis for multi-node coordination, and managing TLS certificates.

### 4. LLM/TTS/STT API Capacity

10,000 concurrent sessions means 10,000 simultaneous streams of:
- **LLM** chat completion requests (continuous during conversation)
- **STT** audio transcription requests (continuous while learner speaks)
- **TTS** synthesis requests (each time the tutor responds)

Required changes:
- **Negotiate rate limits** with SiliconFlow — default API quotas will not support this volume.
- **Consider multiple LLM providers** with a load balancer or fallback strategy to avoid single-provider outages.
- **Use streaming responses** for LLM and TTS to reduce time-to-first-byte (already configured).
- **Cache common responses** — many beginners ask the same questions. A semantic cache in front of the LLM can reduce API calls by 20-40%.

### 5. Observability and Reliability

At scale, you need to know what's happening:

- **Structured logging** (JSON logs) shipped to a centralized system (ELK, Datadog, Grafana Loki).
- **Metrics**: active sessions, LLM/TTS/STT latency p50/p95/p99, error rates, VAD accuracy. Export via OpenTelemetry (LiveKit agents has built-in support).
- **Alerting** on error rate spikes, latency degradation, and worker crash loops.
- **Graceful degradation**: if TTS fails, fall back to a text response. If one LLM provider is slow, route to another.

### 6. Cost Estimation

At 10,000 concurrent sessions with average 15-minute session duration:

| Component | Estimated cost driver |
|-----------|----------------------|
| LLM (DeepSeek-V3) | ~$0.002-0.005 per session (input + output tokens) |
| TTS | ~$0.003-0.01 per session |
| STT | ~$0.002-0.005 per session |
| LiveKit Cloud | Media routing fees per participant-minute |
| Compute (agent workers) | 125-350 machines (cloud VMs or containers) |

Rough monthly cost at sustained 10K concurrent: infrastructure and API costs in the range of $50,000-$150,000/month depending on provider pricing and session length. The dominant costs are compute for agent workers and LLM API usage.
