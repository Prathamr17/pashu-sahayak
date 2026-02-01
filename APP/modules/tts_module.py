# modules/tts_module.py
from openai import OpenAI
from dotenv import load_dotenv
import os

load_dotenv()  # This loads the .env file


client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def speak_text(text: str, output_file: str):
    """
    Converts Hindi text to Hindi audio using OpenAI TTS.
    """
    if not text.strip():
        return

    try:
        with client.audio.speech.with_streaming_response.create(
            model="gpt-4o-mini-tts",   # light & fast
            voice="alloy",             # options: alloy, verse, coral, sage
            input=text
        ) as response:
            response.stream_to_file(output_file)
    except Exception as e:
        print("❌ TTS Error:", e)
