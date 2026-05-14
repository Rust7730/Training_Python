from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from pydub import AudioSegment
import io
import os

app = FastAPI(title="Microservicio de Audio para Kotoba", version="0.1.0")

@app.get("/")
def read_root():
    return {"mensaje": "Servidor de procesamiento de audio activo. ¡Listo para recibir voz!"}

@app.post("/procesar-audio/")
async def procesar_audio(file: UploadFile = File(...)):
    if not file.content_type.startswith("audio/"):
        raise HTTPException(status_code=400, detail="El archivo no es un formato de audio válido.")

    try:
        audio_bytes = await file.read()
        audio_file_like = io.BytesIO(audio_bytes)

        audio = AudioSegment.from_file(audio_file_like)

        duracion_segundos = len(audio) / 1000.0
        canales = audio.channels
        sample_rate = audio.frame_rate

        audio_estandarizado = audio.set_channels(1).set_frame_rate(16000)
        
        output_path = f"temp_{file.filename.split('.')[0]}.wav"
        audio_estandarizado.export(output_path, format="wav")

        return JSONResponse(content={
            "mensaje": "Audio procesado con éxito",
            "archivo_original": file.filename,
            "metadata_original": {
                "duracion_segundos": duracion_segundos,
                "canales": canales,
                "sample_rate": sample_rate
            },
            "estado_conversion": f"Convertido a mono 16kHz y guardado en {output_path}"
        })

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error procesando el audio: {str(e)}")