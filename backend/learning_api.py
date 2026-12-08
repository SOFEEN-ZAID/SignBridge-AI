
import time
import threading

from typing import Literal

from fastapi import (
    APIRouter,
    HTTPException,
    UploadFile,
    File
)

from pydantic import BaseModel, Field

from starlette.concurrency import run_in_threadpool

from core.learning_engine import LearningEngine
from core.learning_assistant import LearningAssistant

from backend.recognition_service import recognition_service


router = APIRouter(
    prefix="/api/learning",
    tags=["Smart Learning Lab"]
)


engine = LearningEngine()

assistant = LearningAssistant(engine)

learning_lock = threading.RLock()

last_frame_time = None

session_active = False


# ==========================================
# REQUEST MODELS
# ==========================================

class StartRequest(BaseModel):

    language: Literal["ASL", "ISL"] = "ASL"

    difficulty: Literal[
        "BEGINNER",
        "INTERMEDIATE",
        "ADVANCED"
    ] = "BEGINNER"


class DifficultyRequest(BaseModel):

    difficulty: Literal[
        "BEGINNER",
        "INTERMEDIATE",
        "ADVANCED"
    ]


class TargetRequest(BaseModel):

    sign: str = Field(
        min_length=1,
        max_length=1
    )


class AssistantRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=500
    )


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def reset_recognition():

    global last_frame_time

    last_frame_time = None

    engine.reset_tracking()

    recognition_service.reset()


def get_learning_state():

    return {

        "success": True,

        "active": session_active,

        "statistics":
            engine.get_statistics(),

        "alphabet":
            engine.get_alphabet(),

        "progress":
            engine.get_alphabet_progress(),

        "recommendations":
            engine.get_recommendations(limit=5),

        "weak_signs":
            engine.get_weak_signs(),

        "awaiting_release":
            engine.awaiting_release

    }


def require_session():

    if not session_active:

        raise HTTPException(
            status_code=409,
            detail="Start a learning session first."
        )


# ==========================================
# LEARNING STATUS
# ==========================================

@router.get("/status")
def learning_status():

    with learning_lock:

        return get_learning_state()


# ==========================================
# START PRACTICE SESSION
# ==========================================

@router.post("/start")
def start_learning(request: StartRequest):

    global session_active

    with learning_lock:

        recognition_service.initialize()

        engine.set_language(
            request.language
        )

        engine.set_difficulty(
            request.difficulty
        )

        reset_recognition()

        session_active = True

        return get_learning_state()


# ==========================================
# STOP PRACTICE SESSION
# ==========================================

@router.post("/stop")
def stop_learning():

    global session_active

    with learning_lock:

        session_active = False

        reset_recognition()

        return get_learning_state()


# ==========================================
# NEXT CHALLENGE
# ==========================================

@router.post("/next")
def next_challenge():

    with learning_lock:

        require_session()

        engine.next_challenge()

        reset_recognition()

        return get_learning_state()


# ==========================================
# SELECT TARGET LETTER
# ==========================================

@router.post("/target")
def select_target(request: TargetRequest):

    with learning_lock:

        require_session()

        try:

            engine.set_target(
                request.sign
            )

        except ValueError as error:

            raise HTTPException(
                status_code=400,
                detail=str(error)
            )

        reset_recognition()

        return get_learning_state()


# ==========================================
# CHANGE DIFFICULTY
# ==========================================

@router.post("/difficulty")
def change_difficulty(
    request: DifficultyRequest
):

    with learning_lock:

        require_session()

        engine.set_difficulty(
            request.difficulty
        )

        reset_recognition()

        return get_learning_state()


# ==========================================
# PERSONALIZED PRACTICE
# ==========================================

@router.post("/personalized")
def toggle_personalized():

    with learning_lock:

        require_session()

        engine.toggle_personalized()

        reset_recognition()

        return get_learning_state()


# ==========================================
# RESET SESSION
# ==========================================

@router.post("/reset")
def reset_session():

    with learning_lock:

        require_session()

        engine.reset_session()

        reset_recognition()

        return get_learning_state()


# ==========================================
# EVALUATE CAMERA FRAME
# ==========================================

def evaluate_frame(image_bytes):

    global last_frame_time

    with learning_lock:

        require_session()

        now = time.monotonic()

        # Do not count interrupted frames
        # as continuous sign holding.

        if (
            last_frame_time is not None
            and now - last_frame_time > 1.0
        ):

            reset_recognition()

        last_frame_time = now

        prediction = recognition_service.predict(

            image_bytes,

            language=engine.language,

            mode="LANDMARK"

        )

        evaluation_prediction = dict(prediction)

        hands = prediction.get(
            "hands_detected", 0
        )

        # Static ASL practice requires one hand.

        if engine.language == "ASL" and hands > 1:

            evaluation_prediction["accepted"] = False

            evaluation_prediction["status"] = (
                "Show only one hand"
            )

        attempt = engine.update(
            evaluation_prediction
        )

        result = {

            "success": True,

            "prediction":
                evaluation_prediction,

            "attempt":
                attempt,

            "statistics":
                engine.get_statistics(),

            "awaiting_release":
                engine.awaiting_release

        }

        # Refresh database progress only when
        # a completed attempt is recorded.

        if attempt is not None:

            result["progress"] = (
                engine.get_alphabet_progress()
            )

            result["recommendations"] = (
                engine.get_recommendations(limit=5)
            )

            result["weak_signs"] = (
                engine.get_weak_signs()
            )

        return result


@router.post("/evaluate")
async def evaluate_sign(
    image: UploadFile = File(...)
):

    try:

        if image.content_type not in [

            "image/jpeg",
            "image/png",
            "image/webp"

        ]:

            raise HTTPException(
                status_code=415,
                detail="Unsupported image format."
            )

        max_size = 5 * 1024 * 1024

        image_bytes = await image.read(
            max_size + 1
        )

        if not image_bytes:

            raise HTTPException(
                status_code=400,
                detail="Image is empty."
            )

        if len(image_bytes) > max_size:

            raise HTTPException(
                status_code=413,
                detail="Image exceeds 5 MB."
            )

        return await run_in_threadpool(
            evaluate_frame,
            image_bytes
        )

    except HTTPException:

        raise

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    finally:

        await image.close()


# ==========================================
# LEARNING PROGRESS
# ==========================================

@router.get("/progress")
def learning_progress():

    with learning_lock:

        return {

            "success": True,

            "language": engine.language,

            "progress":
                engine.get_alphabet_progress(),

            "weak_signs":
                engine.get_weak_signs(),

            "recommendations":
                engine.get_recommendations(limit=5)

        }


# ==========================================
# LEARNING ASSISTANT
# ==========================================

@router.post("/assistant")
def ask_assistant(request: AssistantRequest):

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    with learning_lock:

        answer = assistant.ask(question)

        return {

            "success": True,

            "language": engine.language,

            "question": question,

            "answer": answer

        }


@router.get("/assistant/summary")
def assistant_summary():

    with learning_lock:

        return {

            "success": True,

            "language": engine.language,

            "summary":
                assistant.get_summary(),

            "recommended_difficulty":
                assistant.recommend_difficulty(),

            "practice_plan":
                assistant.get_practice_plan(),

            "feedback":
                assistant.get_feedback()

        }
