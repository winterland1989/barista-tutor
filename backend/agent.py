"""
Barista Tutor - LiveKit Voice Agent

Real-time voice AI agent that teaches barista skills using LiveKit and SiliconFlow LLM.
"""

import json
import os
from dotenv import load_dotenv
from livekit import agents, rtc
from livekit.agents import Agent, AgentSession, RoomInputOptions
from livekit.plugins import openai as openai_plugin
from livekit.plugins.openai import tts as openai_tts
from livekit.plugins import silero

from prompts import get_system_prompt, get_greeting_instruction

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

# SiliconFlow configuration
SILICONFLOW_BASE_URL = os.getenv("SILICONFLOW_BASE_URL", "https://api.siliconflow.cn/v1")
SILICONFLOW_API_KEY = os.getenv("SILICONFLOW_API_KEY", "")
SILICONFLOW_LLM_MODEL = os.getenv("SILICONFLOW_LLM_MODEL", "deepseek-ai/DeepSeek-V3")
SILICONFLOW_TTS_MODEL = os.getenv("SILICONFLOW_TTS_MODEL", "FunAudioLLM/CosyVoice2-0.5B")
SILICONFLOW_TTS_VOICE = os.getenv("SILICONFLOW_TTS_VOICE", "FunAudioLLM/CosyVoice2-0.5B:alex")
SILICONFLOW_STT_MODEL = os.getenv("SILICONFLOW_STT_MODEL", "FunAudioLLM/SenseVoiceSmall")

# Register SiliconFlow TTS model as an audio-stream model (not SSE).
# The LiveKit OpenAI plugin defaults non-OpenAI models to SSE streaming,
# which SiliconFlow doesn't support. Audio-stream mode works correctly.
openai_tts.AUDIO_STREAM_MODELS.add(SILICONFLOW_TTS_MODEL)


class BaristaAgent(Agent):
    """Voice AI barista tutor agent."""

    def __init__(self, skill_level: str = "beginner", machine_type: str = "home_brewing"):
        system_prompt = get_system_prompt(skill_level, machine_type)
        super().__init__(instructions=system_prompt)
        self.skill_level = skill_level
        self.machine_type = machine_type


def create_agent_session() -> AgentSession:
    """Create an AgentSession with SiliconFlow-backed LLM, STT, and TTS."""
    llm = openai_plugin.LLM(
        model=SILICONFLOW_LLM_MODEL,
        base_url=SILICONFLOW_BASE_URL,
        api_key=SILICONFLOW_API_KEY,
    )

    tts = openai_plugin.TTS(
        model=SILICONFLOW_TTS_MODEL,
        voice=SILICONFLOW_TTS_VOICE,
        base_url=SILICONFLOW_BASE_URL,
        api_key=SILICONFLOW_API_KEY,
        response_format="pcm",
    )

    stt = openai_plugin.STT(
        model=SILICONFLOW_STT_MODEL,
        base_url=SILICONFLOW_BASE_URL,
        api_key=SILICONFLOW_API_KEY,
        use_realtime=False,
    )

    vad = silero.VAD.load()

    return AgentSession(
        stt=stt,
        llm=llm,
        tts=tts,
        vad=vad,
    )


server = agents.AgentServer()


@server.rtc_session()
async def entrypoint(ctx: agents.JobContext):
    """Entry point when a participant joins a room."""
    # Extract skill level and machine type from room metadata
    skill_level = "beginner"
    machine_type = "home_brewing"

    room_metadata = ctx.room.metadata
    if room_metadata:
        try:
            meta = json.loads(room_metadata)
            skill_level = meta.get("skill_level", "beginner")
            machine_type = meta.get("machine_type", "home_brewing")
        except (json.JSONDecodeError, AttributeError):
            pass

    agent = BaristaAgent(skill_level=skill_level, machine_type=machine_type)
    session = create_agent_session()

    await session.start(
        room=ctx.room,
        agent=agent,
    )

    # Generate an initial greeting
    greeting_instruction = get_greeting_instruction(skill_level, machine_type)
    await session.generate_reply(instructions=greeting_instruction)


if __name__ == "__main__":
    agents.cli.run_app(server)
