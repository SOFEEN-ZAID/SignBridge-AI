
import json

from typing import Literal

from fastapi import APIRouter

from fastapi.responses import Response

from core.analytics_engine import AnalyticsEngine


router = APIRouter(
    prefix="/api/analytics",
    tags=["Advanced Analytics"]
)


engine = AnalyticsEngine()


# ==========================================
# COMPLETE DASHBOARD
# ==========================================

@router.get("/dashboard")
def get_dashboard():

    return {

        "success": True,

        **engine.get_dashboard_data()

    }


# ==========================================
# OVERALL STATISTICS
# ==========================================

@router.get("/overview")
def get_overview():

    return {

        "success": True,

        "overview": engine.get_overview()

    }


# ==========================================
# MODEL PERFORMANCE
# ==========================================

@router.get("/models")
def get_models():

    models = engine.get_model_performance()

    return {

        "success": True,

        "total_models": len(models),

        "evaluated_models": sum(
            model["accuracy"] is not None
            for model in models
        ),

        "models": models

    }


# ==========================================
# DATASET STATISTICS
# ==========================================

@router.get("/datasets")
def get_datasets():

    datasets = engine.get_dataset_analytics()

    return {

        "success": True,

        "total_images": sum(
            item["total_images"]
            for item in datasets
        ),

        "total_classes": sum(
            item["classes"]
            for item in datasets
        ),

        "datasets": datasets

    }


# ==========================================
# LANGUAGE ANALYTICS
# ==========================================

@router.get("/language/{language}")
def get_language(
    language: Literal["ASL", "ISL"]
):

    return {

        "success": True,

        "analytics":
            engine.get_language_analytics(
                language
            ),

        "mastery":
            engine.get_alphabet_mastery(
                language
            )

    }


# ==========================================
# ALPHABET MASTERY
# ==========================================

@router.get("/mastery/{language}")
def get_mastery(
    language: Literal["ASL", "ISL"]
):

    mastery = engine.get_alphabet_mastery(
        language
    )

    weak_signs = [

        item for item in mastery

        if item["level"] == "Needs practice"

    ]

    strong_signs = [

        item for item in mastery

        if item["level"] == "Strong"

    ]

    return {

        "success": True,

        "language": language,

        "mastery": mastery,

        "weak_signs": weak_signs,

        "strong_signs": strong_signs,

        "practiced_letters": sum(
            item["attempts"] > 0
            for item in mastery
        )

    }


# ==========================================
# DOWNLOAD COMPLETE JSON REPORT
# ==========================================

@router.get("/export")
def export_analytics():

    data = {

        "project": "SignBridge AI Pro",

        **engine.get_dashboard_data()

    }

    content = json.dumps(
        data,
        indent=4,
        ensure_ascii=False
    )

    return Response(

        content=content,

        media_type="application/json",

        headers={

            "Content-Disposition":
                "attachment; filename=signbridge_analytics.json"

        }

    )
