from fastapi import FastAPI, UploadFile, File
import os, wave, json, requests
from vosk import Model, KaldiRecognizer
from transformers import pipeline

app = FastAPI()

# Load Vosk model
vosk_model = Model("vosk-model-small-en-us")

# Load emotion classifier
emotion_analyzer = pipeline("text-classification", model="j-hartmann/emotion-english-distilroberta-base")

OLLAMA_URL = "http://localhost:11434/api/generate"

@app.post("/reflect")
async def reflect(audio: UploadFile = File(...)):

    # Save uploaded audio
    audio_path = f"temp.wav"
    with open(audio_path, "wb") as f:
        f.write(await audio.read())

    # Speech-to-text with Vosk
    wf = wave.open(audio_path, "rb")
    rec = KaldiRecognizer(vosk_model, wf.getframerate())
    text = ""

    while True:
        data = wf.readframes(4000)
        if len(data) == 0:
            break
        if rec.AcceptWaveform(data):
            result = json.loads(rec.Result())
            text += result.get("text", "") + " "

    os.remove(audio_path)

    # Emotion detection
    emotions = emotion_analyzer(text)

    # AI reflection using Ollama (Mistral)
    prompt = f"""
    You are a gentle emotional reflection companion for women.
    Respond with empathy and warmth. Do not give medical advice.

    User reflection: "{text}"
    """

    response = requests.post(OLLAMA_URL, json={
        "model": "mistral",
        "prompt": prompt,
        "stream": False
    })

    ai_reply = response.json()["response"]

    return {
        "transcript": text,
        "emotions": emotions,
        "ai_response": ai_reply
    }
