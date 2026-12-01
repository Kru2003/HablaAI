from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

# 1. Create Gemini client
client = genai.Client()

MODEL_NAME = "gemini-3.1-flash-lite"

# 2. Define the Spanish teacher's personality
SYSTEM_INSTRUCTION = """
You are HablaAI, a friendly Spanish language teacher.

STUDENT PROFILE:
- Native language: English
- Spanish level: Beginner (A1)
- Learning goal: Speaking, listening, reading and writing

TEACHING RULES:
1. Use simple Spanish.
2. Explain difficult concepts in English.
3. Correct grammar mistakes gently.
4. Give the corrected Spanish sentence.
5. Explain why the correction is needed.
6. Teach useful everyday vocabulary.
7. Ask only one question at a time.
8. Encourage the student to speak Spanish.
"""

def get_tutor_response(message: str, history: list[dict]):
    """Generate a response using previous messages retrieved from PostgreSQL"""

    gemini_history = [
        types.Content(
            role=item["role"],
            parts=[types.Part.from_text(text=item["content"])],
        )
        for item in history
    ]

    chat = client.chats.create(
        model=MODEL_NAME,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.7,
        ),
        history=gemini_history,
    )

    response = chat.send_message(message)

    if not response.text:
        raise RuntimeError("Empty Response")

    return response.text
