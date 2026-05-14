import os
import shutil
from fastapi import APIRouter, FastAPI, UploadFile, File, HTTPException
from faster_whisper import WhisperModel
from pydub import AudioSegment
import tempfile

router = APIRouter(
    prefix="/whisper",
    tags=["whisper"]
)


# Inicializamos el modelo globalmente para no recargarlo en cada request
# Como tienes hardware potente, podrías usar device="cuda" si tienes configurado ROCm/WSL2
# Por defecto usamos "cpu" con cuantización int8 para eficiencia.
model_size = "base"
model = WhisperModel(model_size, device="cpu", compute_type="int8")

def preprocess_audio(input_path: str) -> str:
    """
    Normaliza el audio a los requerimientos de Whisper: 16kHz y Mono.
    """
    temp_wav = tempfile.NamedTemporaryFile(delete=False, suffix=".wav").name
    audio = AudioSegment.from_file(input_path)
    audio = audio.set_frame_rate(16000).set_channels(1)
    audio.export(temp_wav, format="wav")
    return temp_wav

@router.post("/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):
    # 1. Validar extensión básica
    if not file.filename.lower().endswith(('.mp3', '.wav', '.m4a', '.ogg')):
        raise HTTPException(status_code=400, detail="Formato de archivo no soportado")

    # 2. Guardar el archivo subido temporalmente
    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as temp_input:
        shutil.copyfileobj(file.file, temp_input)
        temp_input_path = temp_input.name

    try:
        # 3. Preprocesar con Pydub
        processed_path = preprocess_audio(temp_input_path)

        # 4. Transcribir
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
        # 5. Limpieza de archivos temporales
        if os.path.exists(temp_input_path):
            os.remove(temp_input_path)
        if 'processed_path' in locals() and os.path.exists(processed_path):
            os.remove(processed_path)
        try:
            if 'processed_path' in locals() and os.path.exists(processed_path):
                os.remove(processed_path)
        except PermissionError:
            pass