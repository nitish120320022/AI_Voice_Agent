from fastapi import FastAPI, UploadFile, File
from fastapi.responses import JSONResponse
import whisper
import subprocess
import json
from calendar_integration import create_calendar_event

app = FastAPI()

model = whisper.load_model("small")

@app.post("/process-audio/")
async def process_audio(file: UploadFile = File(...)):
    
    with open("temp.wav", "wb") as f:
        f.write(await file.read())

    # Speech to Text
    result = model.transcribe("temp.wav")
    user_text = result["text"]

    # Send to LLM (Ollama)
    prompt = f"""
    Extract the following details from this conversation:
    - name
    - date
    - time
    - meeting_title (optional)

    If missing, return null.

    Conversation: {user_text}
    Return JSON only.
    """

    ollama_response = subprocess.run(
        ["ollama", "run", "phi3", prompt],
        capture_output=True,
        text=True
    )

    try:
        extracted = json.loads(ollama_response.stdout)
    except:
        return JSONResponse({"error": "Could not parse LLM output", "text": user_text})

    if extracted.get("name") and extracted.get("date") and extracted.get("time"):
        event_link = create_calendar_event(extracted)
        return {"message": "Event Created", "link": event_link}
    else:
        return {"message": "Missing details", "data": extracted}