import os
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

try:
    response = client.models.generate_content(
        model='gemini-2.5-pro',
        contents="Hello, this is a test."
    )
    print("SUCCESS:", response.text)
except Exception as e:
    import traceback
    traceback.print_exc()
    print("ERROR:", str(e))
