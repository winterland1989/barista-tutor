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
