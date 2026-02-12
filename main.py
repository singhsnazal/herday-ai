from fastapi import FastAPI, UploadFile, File, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from groq import Groq
import whisper
import os
import csv
from datetime import datetime
from transformers import pipeline
from collections import Counter

# 🔐 Load environment variables
load_dotenv()
os.environ["TOKENIZERS_PARALLELISM"] = "false"

# 🔑 Groq client
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

app = FastAPI()
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

# 🎙 Load models
model = whisper.load_model("base")

emotion_model = pipeline(
    "text-classification",
    model="j-hartmann/emotion-english-distilroberta-base"
)

# =========================================================
# 📁 Save Emotion Log (SAFE)
# =========================================================
def log_emotion(text, emotion):
    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    day_name = now.strftime("%A")
    time_str = now.strftime("%H:%M:%S")

    with open("emotion_log.csv", "a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([date_str, day_name, time_str, emotion, text])

# =========================================================
# 🎭 Detect Emotion
# =========================================================
def detect_emotion(text):
    try:
        return emotion_model(text)[0]['label']
    except:
        return "neutral"

# =========================================================
# 🤖 Groq AI Reply
# =========================================================
def ai_reply(text, emotion):

    system_prompt = """
    You are HerDay AI, a caring and emotionally intelligent voice companion.
    Respond warmly, naturally, and supportively.
    Be honest but kind.
    Do NOT give medical advice.
    """

    user_prompt = f"""
    The user currently feels: {emotion}

    User said:
    {text}
    """

    try:
        completion = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=400
        )

        return completion.choices[0].message.content.strip()

    except Exception as e:
        print("Groq Error:", e)
        return "I'm having trouble generating a response right now."

# =========================================================
# 🌐 Homepage
# =========================================================
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

# =========================================================
# 🎙 Reflect Endpoint
# =========================================================
@app.post("/reflect")
async def reflect(audio: UploadFile = File(...)):

    path = "temp.wav"

    with open(path, "wb") as f:
        f.write(await audio.read())

    try:
        text = model.transcribe(path)["text"].strip()
    except:
        os.remove(path)
        return {"text": "", "emotion": "neutral", "reply": "Could not process audio."}

    emotion = detect_emotion(text)
    reply = ai_reply(text, emotion)

    log_emotion(text, emotion)

    os.remove(path)

    return {
        "text": text,
        "emotion": emotion,
        "reply": reply
    }

# =========================================================
# 📊 Logs by Day (SAFE)
# =========================================================
@app.get("/logs/{day}")
def get_logs(day: str):

    results = []

    try:
        with open("emotion_log.csv", "r", encoding="utf-8") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) >= 5 and row[1].lower() == day.lower():
                    results.append({
                        "date": row[0],
                        "day": row[1],
                        "time": row[2],
                        "emotion": row[3],
                        "text": row[4]
                    })
    except FileNotFoundError:
        pass

    return results

# =========================================================
# 📈 Emotion Average Analyzer (SAFE)
# =========================================================
@app.get("/analysis/average")
def emotion_average():

    emotions = []

    try:
        with open("emotion_log.csv", "r", encoding="utf-8") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) >= 5:
                    emotions.append(row[3])
    except FileNotFoundError:
        return {"message": "No data yet"}

    if not emotions:
        return {"message": "No data yet"}

    count = Counter(emotions)
    total = sum(count.values())
    dominant = count.most_common(1)[0][0]

    positivity = count.get("joy", 0) / total
    negativity = (
        count.get("anger", 0)
        + count.get("sadness", 0)
        + count.get("fear", 0)
    ) / total

    return {
        "total_entries": total,
        "emotion_counts": dict(count),
        "dominant_emotion": dominant,
        "positivity_ratio": round(positivity, 2),
        "negativity_ratio": round(negativity, 2)
    }

# =========================================================
# 🧠 Intelligent Feedback Analyzer (FIXED + SAFE)
# =========================================================
@app.get("/analysis/feedback")
def emotional_feedback():

    texts = []
    emotions = []

    try:
        with open("emotion_log.csv", "r", encoding="utf-8") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) >= 5:
                    emotions.append(row[3])
                    texts.append(row[4])
    except FileNotFoundError:
        return {"message": "No data yet"}

    if not texts:
        return {"message": "No data yet"}

    # Limit to last 20 reflections (avoid token overflow)
    texts = texts[-20:]
    emotion_summary = Counter(emotions)

    combined_text = "\n".join(texts)

    prompt = f"""
    Emotion Frequency:
    {emotion_summary}

    Reflections:
    {combined_text}

    Analyze deeply:

    1. Overall emotional trend
    2. Complaining patterns
    3. Blaming vs responsibility
    4. Emotional growth
    5. Honest but kind feedback

    Be specific and insightful.
    """

    try:
        completion = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": "You are an emotionally intelligent growth coach."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            max_tokens=600
        )

        feedback_text = completion.choices[0].message.content.strip()
        return {"feedback": feedback_text}

    except Exception as e:
        print("Groq Error:", e)
        return {"message": "Error generating feedback"}
