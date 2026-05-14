from fastapi import APIRouter, Depends, HTTPException, Path
from starlette import status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Annotated, Optional
from models import Exercise
from database import SessionLocal
from .auth import get_current_user

router = APIRouter(
    prefix="/exercises",
    tags=["exercises"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]

VALID_LEVELS = {"A1", "A2", "B1", "B2", "C1", "C2"}


class ExerciseRequest(BaseModel):
    phrase: str = Field(min_length=3)
    translation: Optional[str] = Field(default=None)
    level: str = Field(min_length=2, max_length=2)
    category: Optional[str] = Field(default=None)
    is_active: bool = Field(default=True)


# ------------------------------------------------------------------ #
#  Endpoints                                                           #
# ------------------------------------------------------------------ #

@router.get("/", status_code=status.HTTP_200_OK)
async def get_all_exercises(db: db_dependency, user: user_dependency):
    """Retorna todos los ejercicios activos."""
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return db.query(Exercise).filter(Exercise.is_active == True).all()


@router.get("/level/{level}", status_code=status.HTTP_200_OK)
async def get_exercises_by_level(
    db: db_dependency,
    user: user_dependency,
    level: str = Path(min_length=2, max_length=2)
):
    """Retorna ejercicios activos filtrados por nivel CEFR (A1, A2, B1...)."""
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    if level.upper() not in VALID_LEVELS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid level. Must be one of: {', '.join(VALID_LEVELS)}"
        )
    return db.query(Exercise).filter(
        Exercise.level == level.upper(),
        Exercise.is_active == True
    ).all()


@router.get("/{exercise_id}", status_code=status.HTTP_200_OK)
async def get_exercise(
    db: db_dependency,
    user: user_dependency,
    exercise_id: int = Path(gt=0)
):
    """Retorna un ejercicio por ID."""
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    exercise = db.query(Exercise).filter(Exercise.id == exercise_id).first()
    if exercise is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exercise {exercise_id} not found")
    return exercise


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_exercise(
    db: db_dependency,
    user: user_dependency,
    exercise_request: ExerciseRequest
):
    """Crea un nuevo ejercicio. Solo admin."""
    if user is None or user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    if exercise_request.level.upper() not in VALID_LEVELS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid level. Must be one of: {', '.join(VALID_LEVELS)}"
        )
    exercise = Exercise(
        phrase=exercise_request.phrase,
        translation=exercise_request.translation,
        level=exercise_request.level.upper(),
        category=exercise_request.category,
        is_active=exercise_request.is_active
    )
    db.add(exercise)
    db.commit()
    db.refresh(exercise)
    return exercise


@router.put("/{exercise_id}", status_code=status.HTTP_204_NO_CONTENT)
async def update_exercise(
    db: db_dependency,
    user: user_dependency,
    exercise_request: ExerciseRequest,
    exercise_id: int = Path(gt=0)
):
    """Actualiza un ejercicio. Solo admin."""
    if user is None or user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    exercise = db.query(Exercise).filter(Exercise.id == exercise_id).first()
    if exercise is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exercise {exercise_id} not found")
    if exercise_request.level.upper() not in VALID_LEVELS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid level. Must be one of: {', '.join(VALID_LEVELS)}"
        )
    exercise.phrase = exercise_request.phrase
    exercise.translation = exercise_request.translation
    exercise.level = exercise_request.level.upper()
    exercise.category = exercise_request.category
    exercise.is_active = exercise_request.is_active
    db.commit()


@router.delete("/{exercise_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_exercise(
    db: db_dependency,
    user: user_dependency,
    exercise_id: int = Path(gt=0)
):
    """Soft delete — desactiva el ejercicio. Solo admin."""
    if user is None or user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    exercise = db.query(Exercise).filter(Exercise.id == exercise_id).first()
    if exercise is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exercise {exercise_id} not found")
    exercise.is_active = False
    db.commit()