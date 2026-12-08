
from pathlib import Path
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "models"


app = FastAPI(
    title="SignBridge AI Pro API",
    description="ASL and ISL Intelligent Recognition Platform",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"]
)


@app.get("/")
def home():

    return {
        "project": "SignBridge AI Pro",
        "version": "1.0.0",
        "status": "running",
        "languages": ["ASL", "ISL"],
        "documentation": "/docs"
    }


@app.get("/api/health")
def health():

    return {
        "status": "healthy",
        "backend": "FastAPI",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/api/models")
def model_status():

    models = [

        (
            "ASL CNN",
            "asl_model.keras",
            "asl_labels.json"
        ),

        (
            "ISL CNN",
            "isl_model.keras",
            "isl_labels.json"
        ),

        (
            "ASL Random Forest",
            "asl_landmark_model.joblib",
            "asl_landmark_labels.json"
        ),

        (
            "ISL Random Forest",
            "isl_landmark_model.joblib",
            "isl_landmark_labels.json"
        ),

        (
            "ASL Improved Random Forest",
            "asl_landmark_improved.joblib",
            "asl_landmark_improved_labels.json"
        ),

        (
            "ASL LSTM",
            "asl_lstm.keras",
            "asl_lstm_labels.json"
        ),

        (
            "ISL LSTM",
            "isl_lstm.keras",
            "isl_lstm_labels.json"
        )

    ]

    results = []

    for name, model, labels in models:

        available = (
            (MODEL_DIR / model).is_file()
            and
            (MODEL_DIR / labels).is_file()
        )

        results.append({
            "name": name,
            "available": available
        })

    return {
        "total_models": len(results),
        "available_models": sum(
            item["available"]
            for item in results
        ),
        "models": results
    }


@app.get("/api/languages")
def languages():

    return {

        "ASL": {
            "name": "American Sign Language",
            "static_classes": 24,
            "dynamic_classes": ["J", "Z"],
            "dynamic_rejection_class": "OTHER"
        },

        "ISL": {
            "name": "Indian Sign Language",
            "static_classes": 26,
            "dynamic_classes": []
        }

    }


from fastapi import (
    UploadFile,
    File,
    Form,
    HTTPException
)

from starlette.concurrency import run_in_threadpool

from backend.recognition_service import (
    recognition_service
)


@app.get("/api/recognition/status")
def recognition_status():

    return recognition_service.get_status()


@app.post("/api/recognition/initialize")
def initialize_recognition():

    try:

        recognition_service.initialize()

        return {

            "success": True,

            "message": "AI models initialized",

            "status":
                recognition_service.get_status()

        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@app.post("/api/recognition/predict")
async def predict_sign(

    image: UploadFile = File(...),

    language: str = Form("ASL"),

    mode: str = Form("LANDMARK")

):

    try:

        if image.content_type not in [
            "image/jpeg",
            "image/png",
            "image/webp"
        ]:

            raise HTTPException(
                status_code=415,
                detail="Unsupported image format"
            )

        image_bytes = await image.read(
            5 * 1024 * 1024 + 1
        )

        if not image_bytes:

            raise HTTPException(
                status_code=400,
                detail="Empty image"
            )

        if len(image_bytes) > 5 * 1024 * 1024:

            raise HTTPException(
                status_code=413,
                detail="Image exceeds 5 MB"
            )

        result = await run_in_threadpool(

            recognition_service.predict,

            image_bytes,

            language,

            mode

        )

        return result

    except HTTPException:

        raise

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    finally:

        await image.close()


@app.post("/api/recognition/reset")
def reset_recognition():

    return recognition_service.reset()


@app.on_event("shutdown")
def shutdown_recognition():

    recognition_service.close()

from backend.history_api import router as history_router

app.include_router(history_router)

from backend.learning_api import router as learning_router

app.include_router(learning_router)

from backend.analytics_api import router as analytics_router

app.include_router(analytics_router)