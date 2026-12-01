from pydantic import BaseModel, Field

class StudentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    native_language: str = "English"
    spanish_level: str = "A1"

class StudentResponse(BaseModel):
    id: int
    name: str
    native_language: str
    spanish_level: str
    model_config = {"from_attributes": True}

class ConversationResponse(BaseModel):
    id: str
    student_id: int
    model_config = {"from_attributes": True}

class ChatRequest(BaseModel):
    student_id: int
    conversation_id: str
    message: str = Field(min_length=1, max_length=4000)

class ChatResponse(BaseModel):
    conversation_id: str
    reply: str

class MessageResponse(BaseModel):
    id: int
    role: str
    content: str
    model_config = {"from_attributes": True}
