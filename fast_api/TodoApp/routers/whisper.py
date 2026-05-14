import os
import shutil
import Levenshtein
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from faster_whisper import WhisperModel
from pydub import AudioSegment
from sqlalchemy.orm import Session
from typing import Annotated
from database import SessionLocal
from models import Exercise, ExerciseResult
from .auth import get_current_user
from datetime import datetime, timezone
from config import ANTHROPIC_API_KEY, GROK_API_KEY, GEMINI_API_KEY, GEMINI_MODEL, LLM_PROVIDER
import tempfile
import httpx
import json

router = APIRouter(
    prefix="/whisper",
    tags=["whisper"]
)

# --- DB dependency ---
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]

# --- Whisper model ---
model_size = "base"
model = WhisperModel(model_size, device="cpu", compute_type="int8")


# ------------------------------------------------------------------ #
#  Helpers                                                             #
# ------------------------------------------------------------------ #

def preprocess_audio(input_path: str) -> str:
    """Normaliza el audio a 16kHz mono para Whisper."""
    temp_wav = tempfile.NamedTemporaryFile(delete=False, suffix=".wav").name
    audio = AudioSegment.from_file(input_path)
    audio = audio.set_frame_rate(16000).set_channels(1)
    audio.export(temp_wav, format="wav")
    return temp_wav


def calculate_similarity(original: str, transcription: str) -> float:
    """
    Calcula similitud entre frase esperada y transcripción usando Levenshtein.
    Devuelve un score de 0 a 100.
    """
    original = original.lower().strip()
    transcription = transcription.lower().strip()
    distance = Levenshtein.distance(original, transcription)
    max_len = max(len(original), len(transcription), 1)
    similarity = (1 - distance / max_len) * 100
    return round(similarity, 2)


async def evaluate_with_llm(phrase: str, transcription: str, expected_level: str) -> dict:
    """
    Llama al LLM configurado (Anthropic o Grok) para evaluar pronunciación y nivel.
    Devuelve un dict con llm_score, feedback, detected_level, corrections.
    """
    prompt = f"""You are an English pronunciation and fluency evaluator, similar to Duolingo.
    
A student was asked to say the following phrase in English:
EXPECTED: "{phrase}"
EXPECTED LEVEL: {expected_level}

What Whisper (speech-to-text) captured from the student's audio:
TRANSCRIPTION: "{transcription}"

Evaluate the student's performance and respond ONLY with a valid JSON object, no extra text, no markdown, using this exact structure:
{{
  "llm_score": <number from 0 to 100>,
  "feedback": "<brief encouraging feedback in Spanish, 2-3 sentences max, Duolingo style>",
  "detected_level": "<CEFR level you estimate: A1, A2, B1, B2, C1 or C2>",
  "corrections": "<specific corrections if any, or 'Great job!' if none needed>"
}}"""

    if LLM_PROVIDER == "grok":
        raw_text = await _call_grok(prompt)
    elif LLM_PROVIDER == "gemini":
        raw_text = await _call_gemini(prompt)
    else:
        raw_text = await _call_anthropic(prompt)

    try:
        # Gemini a veces envuelve el JSON en markdown ```json ... ```
        clean = raw_text.replace("```json", "").replace("```", "").strip()
        return json.loads(clean)
    except json.JSONDecodeError:
        return {
            "llm_score": 50.0,
            "feedback": "No se pudo procesar la evaluación correctamente.",
            "detected_level": "N/A",
            "corrections": raw_text
        }


async def _call_anthropic(prompt: str) -> str:
    """Llama a Claude (Anthropic)."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "Content-Type": "application/json",
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01"
            },
            json={
                "model": "claude-sonnet-4-20250514",
                "max_tokens": 500,
                "messages": [{"role": "user", "content": prompt}]
            },
            timeout=30.0
        )
    if response.status_code != 200:
        raise HTTPException(status_code=500, detail=f"Anthropic error: {response.text}")
    data = response.json()
    return data["content"][0]["text"].strip()


async def _call_grok(prompt: str) -> str:
    """Llama a Grok (xAI) — formato compatible con OpenAI."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.x.ai/v1/chat/completions",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {GROK_API_KEY}"
            },
            json={
                "model": "grok-3-mini",
                "max_tokens": 500,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are an English pronunciation evaluator. Always respond with valid JSON only."
                    },
                    {"role": "user", "content": prompt}
                ]
            },
            timeout=30.0
        )
    if response.status_code != 200:
        raise HTTPException(status_code=500, detail=f"Grok error: {response.text}")
    data = response.json()
    return data["choices"][0]["message"]["content"].strip()


async def _call_gemini(prompt: str) -> str:
    """Llama a Gemini (Google) — modelo configurable desde .env."""
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models"
        f"/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    )
    async with httpx.AsyncClient() as client:
        response = await client.post(
            url,
            headers={"Content-Type": "application/json"},
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "maxOutputTokens": 500,
                    "temperature": 0.3
                }
            },
            timeout=30.0
        )

    if response.status_code == 429:
        raise HTTPException(
            status_code=429,
            detail=(
                f"Gemini quota agotada para el modelo '{GEMINI_MODEL}'. "
                f"Opciones: espera unos minutos, cambia GEMINI_MODEL a "
                f"'gemini-2.0-flash-lite' o 'gemini-1.5-flash' en tu .env, "
                f"o cambia LLM_PROVIDER a 'anthropic'."
            )
        )

    if response.status_code != 200:
        raise HTTPException(status_code=500, detail=f"Gemini error: {response.text}")

    data = response.json()
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()


# ------------------------------------------------------------------ #
#  Endpoints                                                           #
# ------------------------------------------------------------------ #

@router.post("/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):
    """Transcripción simple sin evaluación."""
    if not file.filename.lower().endswith(('.mp3', '.wav', '.m4a', '.ogg')):
        raise HTTPException(status_code=400, detail="Formato de archivo no soportado")

    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as temp_input:
        shutil.copyfileobj(file.file, temp_input)
        temp_input_path = temp_input.name

    try:
        processed_path = preprocess_audio(temp_input_path)
        segments, info = model.transcribe(processed_path, beam_size=5)

        results = []
        for segment in segments:
            results.append({
                "start": round(segment.start, 2),
                "end": round(segment.end, 2),
                "text": segment.text.strip()
            })

        return {
            "language": info.language,
            "language_probability": info.language_probability,
            "transcription": results,
            "full_text": " ".join([s["text"] for s in results])
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error procesando audio: {str(e)}")

    finally:
        if os.path.exists(temp_input_path):
            os.remove(temp_input_path)
        if 'processed_path' in locals() and os.path.exists(processed_path):
            os.remove(processed_path)


@router.post("/evaluate/{exercise_id}", status_code=201)
async def evaluate_pronunciation(
    exercise_id: int,
    db: db_dependency,
    user: user_dependency,
    file: UploadFile = File(...)
):
    """
    Recibe audio + exercise_id, transcribe con Whisper,
    calcula similarity score y evalúa con LLM.
    Guarda el resultado y lo retorna.
    """
    # 1. Validar ejercicio
    exercise = db.query(Exercise).filter(
        Exercise.id == exercise_id,
        Exercise.is_active == True
    ).first()

    if exercise is None:
        raise HTTPException(status_code=404, detail=f"Exercise {exercise_id} not found")

    # 2. Validar formato de audio
    if not file.filename.lower().endswith(('.mp3', '.wav', '.m4a', '.ogg')):
        raise HTTPException(status_code=400, detail="Formato de archivo no soportado")

    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as temp_input:
        shutil.copyfileobj(file.file, temp_input)
        temp_input_path = temp_input.name

    try:
        # 3. Preprocesar y transcribir con word timestamps
        processed_path = preprocess_audio(temp_input_path)

        segments, info = model.transcribe(
            processed_path,
            beam_size=5,
            word_timestamps=True
        )

        # 4. Extraer transcripción completa y word timestamps
        full_text_parts = []
        word_timestamps = []

        for segment in segments:
            full_text_parts.append(segment.text.strip())
            if segment.words:
                for word in segment.words:
                    word_timestamps.append({
                        "word": word.word.strip(),
                        "start": round(word.start, 2),
                        "end": round(word.end, 2),
                        "probability": round(word.probability, 3)
                    })

        transcription = " ".join(full_text_parts)

        # 5. Calcular similarity score con Levenshtein
        similarity_score = calculate_similarity(exercise.phrase, transcription)

        # 6. Evaluar con LLM
        llm_result = await evaluate_with_llm(
            phrase=exercise.phrase,
            transcription=transcription,
            expected_level=exercise.level
        )

        # 7. Guardar resultado en DB
        result = ExerciseResult(
            user_id=user.get("id"),
            exercise_id=exercise_id,
            transcription=transcription,
            similarity_score=similarity_score,
            llm_score=llm_result.get("llm_score"),
            llm_feedback=llm_result.get("feedback"),
            detected_level=llm_result.get("detected_level"),
            word_timestamps=word_timestamps,
            created_at=datetime.now(timezone.utc)
        )
        db.add(result)
        db.commit()
        db.refresh(result)

        # 8. Respuesta
        return {
            "result_id": result.id,
            "exercise": {
                "id": exercise.id,
                "phrase": exercise.phrase,
                "translation": exercise.translation,
                "level": exercise.level,
                "category": exercise.category
            },
            "transcription": transcription,
            "scores": {
                "similarity_score": similarity_score,
                "llm_score": llm_result.get("llm_score")
            },
            "llm_evaluation": {
                "feedback": llm_result.get("feedback"),
                "detected_level": llm_result.get("detected_level"),
                "corrections": llm_result.get("corrections")
            },
            "word_timestamps": word_timestamps,
            "language_detected": info.language,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error evaluando audio: {str(e)}")

    finally:
        if os.path.exists(temp_input_path):
            os.remove(temp_input_path)
        if 'processed_path' in locals() and os.path.exists(processed_path):
            os.remove(processed_path)