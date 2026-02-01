# modules/stt_module.py
from openai import OpenAI
from dotenv import load_dotenv
import os

load_dotenv()  # This loads the .env file


client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def transcribe_audio(file_path: str) -> str:
    """
    Uses OpenAI Whisper API to transcribe Hindi or multilingual speech.
    """
    try:
        with open(file_path, "rb") as audio_file:
            transcription = client.audio.transcriptions.create(
                model="gpt-4o-mini-transcribe",  # fast + multilingual
                file=audio_file,
                response_format="text"
            )
        return transcription.strip()
    except Exception as e:
        print("❌ STT Error:", e)
        return ""
