
import csv
import io

from typing import Literal, Optional

from fastapi import (
    APIRouter,
    HTTPException,
    Query
)

from fastapi.responses import StreamingResponse

from pydantic import BaseModel, Field

from core.database import Database


router = APIRouter(
    prefix="/api/history",
    tags=["Recognition History"]
)


database = Database()


class SentenceRequest(BaseModel):

    language: Literal["ASL", "ISL"]

    sentence: str = Field(
        min_length=1,
        max_length=500
    )


def get_filtered_sentences(
    language="ALL",
    search="",
    limit=1000
):

    records = database.get_sentences(
        language=None if language == "ALL"
        else language,
        limit=1000
    )

    keyword = search.strip().lower()

    if keyword:

        records = [

            item for item in records

            if keyword in item.get(
                "sentence", ""
            ).lower()

        ]

    return records[:limit]


@router.get("/sentences")
def get_sentences(

    language: Literal[
        "ALL", "ASL", "ISL"
    ] = "ALL",

    search: str = Query(
        default="",
        max_length=500
    ),

    limit: int = Query(
        default=100,
        ge=1,
        le=1000
    )

):

    records = get_filtered_sentences(
        language,
        search,
        limit
    )

    return {

        "success": True,

        "count": len(records),

        "sentences": records

    }


@router.post("/sentences")
def save_sentence(request: SentenceRequest):

    sentence = request.sentence.strip()

    if not sentence:

        raise HTTPException(
            status_code=400,
            detail="Sentence cannot be empty"
        )

    sentence_id = database.save_sentence(
        request.language,
        sentence
    )

    if sentence_id is None:

        raise HTTPException(
            status_code=500,
            detail="Unable to save sentence"
        )

    return {

        "success": True,

        "message": "Sentence saved successfully",

        "id": sentence_id,

        "language": request.language,

        "sentence": sentence

    }


@router.delete("/sentences/{sentence_id}")
def delete_sentence(sentence_id: int):

    if sentence_id <= 0:

        raise HTTPException(
            status_code=400,
            detail="Invalid sentence ID"
        )

    database.delete_sentence(sentence_id)

    return {

        "success": True,

        "message": "Delete request completed",

        "id": sentence_id

    }


@router.get("/statistics")
def get_statistics():

    return {

        "success": True,

        "statistics":
            database.get_statistics()

    }


@router.get("/export")
def export_history(

    language: Literal[
        "ALL", "ASL", "ISL"
    ] = "ALL",

    search: str = Query(
        default="",
        max_length=500
    )

):

    records = get_filtered_sentences(
        language,
        search,
        1000
    )

    output = io.StringIO()

    writer = csv.writer(output)

    writer.writerow([

        "ID",

        "Language",

        "Sentence",

        "Characters",

        "Words",

        "Created At"

    ])

    for item in records:

        sentence = item.get(
            "sentence", ""
        )

        # Prevent spreadsheet formula injection.

        if sentence.lstrip().startswith(
            ("=", "+", "-", "@")
        ):

            sentence = "'" + sentence

        writer.writerow([

            item.get("id", ""),

            item.get("language", ""),

            sentence,

            item.get("characters", 0),

            item.get("words", 0),

            item.get("created_at", "")

        ])

    content = output.getvalue()

    return StreamingResponse(

        iter(["\ufeff" + content]),

        media_type="text/csv; charset=utf-8",

        headers={

            "Content-Disposition":
                "attachment; filename=signbridge_history.csv"

        }

    )
