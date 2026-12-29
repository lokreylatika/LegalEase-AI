import os
from pathlib import Path
from google import genai
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env", override=True)

client = genai.Client(
    api_key=os.environ["GOOGLE_API_KEY"]
)

model = os.environ["GEMINI_MODEL"]

print("Using model:", model)

response = client.models.generate_content(
    model=model,
    contents="Explain a non-disclosure agreement in simple words."
)

print(response.text)