from database import Base
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Float, DateTime, JSON
from sqlalchemy.orm import relationship
from datetime import datetime, timezone


class Users(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True)
    username = Column(String, unique=True)
    first_name = Column(String)
    last_name = Column(String)
    hashed_password = Column(String)
    is_active = Column(Boolean, default=True)
    role = Column(String)
    phone_number = Column(String)

    results = relationship("ExerciseResult", back_populates="user")


class Todos(Base):
    __tablename__ = 'todos'

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String)
    description = Column(String)
    priority = Column(Integer)
    complete = Column(Boolean, default=False)
    owner_id = Column(Integer, ForeignKey("users.id"))


class Exercise(Base):
    __tablename__ = 'exercises'

    id = Column(Integer, primary_key=True, index=True)
    phrase = Column(String, nullable=False)               
    translation = Column(String, nullable=True)         
    level = Column(String, nullable=False)               
    category = Column(String, nullable=True)            
    is_active = Column(Boolean, default=True)

    results = relationship("ExerciseResult", back_populates="exercise")


class ExerciseResult(Base):
    __tablename__ = 'exercise_results'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    exercise_id = Column(Integer, ForeignKey("exercises.id"), nullable=False)

    transcription = Column(String, nullable=True)         
    similarity_score = Column(Float, nullable=True)       
    llm_score = Column(Float, nullable=True)             
    llm_feedback = Column(String, nullable=True)          
    detected_level = Column(String, nullable=True)        
    word_timestamps = Column(JSON, nullable=True)        
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("Users", back_populates="results")
    exercise = relationship("Exercise", back_populates="results") 