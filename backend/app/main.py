import logging
import uuid

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import select 
from sqlalchemy.orm import Session

from app.spanish_tutor import get_tutor_response
from app.database import get_db
from app.models import Student, Conversation, Message
from app.schemas import (
    StudentCreate,
    StudentResponse,
    ConversationResponse,
    ChatRequest,
    ChatResponse,
    MessageResponse,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


app = FastAPI(
    title="HablaAI",
    description="AI-powered Spanish learning application",
    version="0.3.0"
)

@app.get("/")
def home():
    return {
        "message": "Welcome to HablaAI!",
        "status": "running"
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }

# 1. Register a student
@app.post("/students", response_model=StudentResponse)
def create_student(request: StudentCreate, db: Session = Depends(get_db), ):
    student = Student (
        name = request.name,
        native_language = request.native_language,
        spanish_level = request.spanish_level,
    )
    db.add(student)
    db.commit()
    db.refresh(student)

    return student

# 2. Create a conversation for a student
@app.post("/students/{student_id}/conversations", response_model=ConversationResponse)
def create_conversation(student_id: int, db: Session = Depends(get_db), ):
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found", )

    conversation = Conversation (
        id = str(uuid.uuid4()),
        student_id = student_id,
    )

    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    return conversation

# 3. Send a message to HablaAI
@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, db: Session = Depends(get_db), ):
    message = request.message.strip()

    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.", )

    # Check whether the student exists
    student = db.get(Student, request.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found", )

    # Check whether the conversation belongs to this student
    conversation = db.get(Conversation, request.conversation_id)

    if (not conversation or conversation.student_id != request.student_id):
        raise HTTPException(status_code=404, detail="Conversation not found for this student", )

    # Load previous messages from PostgreSQL
    statement = (
        select(Message)
        .where(
            Message.conversation_id == request.conversation_id
        )
        .order_by(Message.id)
    )

    previous_messages = db.scalars(statement).all()

    history = [
        {
            "role": item.role,
            "content": item.content,
        }
        for item in previous_messages
    ]

    try:
        reply = get_tutor_response(
            message=message,
            history=history,
        )

    except Exception:
        logger.exception("Gemini request failed")

        raise HTTPException(
            status_code=502,
            detail="The Spanish tutor could not get a response. Please try again.",
        )

    # Save both messages to PostgreSQL
    user_message = Message(
        conversation_id=request.conversation_id,
        role="user",
        content=message,
    )

    assistant_message = Message(
        conversation_id=request.conversation_id,
        role="model",
        content=reply,
    )

    db.add_all([user_message, assistant_message])
    db.commit()

    return ChatResponse(
        conversation_id=request.conversation_id,
        reply=reply,
    )

# 4. Retrieve conversation history
@app.get("/conversations/{conversation_id}/messages", response_model=list[MessageResponse], )
def get_conversation_messages(conversation_id: str, db: Session = Depends(get_db), ):
    conversation = db.get(Conversation, conversation_id)
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found.", )

    statement = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.id)
    )

    messages = db.scalars(statement).all()
    return messages
