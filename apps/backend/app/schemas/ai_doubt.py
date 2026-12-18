from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


AIMessageRole = Literal["student", "assistant", "system"]


class AIDoubtSessionCreateIn(BaseModel):
    subject_id: uuid.UUID
    chapter_id: Optional[uuid.UUID] = None
    concept_id: Optional[uuid.UUID] = None
    title: Optional[str] = Field(default=None, max_length=200)


class AIDoubtMessageCreateIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class AIDoubtEscalateIn(BaseModel):
    concept_id: Optional[uuid.UUID] = None
    doubt_text: str = Field(min_length=3, max_length=2000)


class AIDoubtMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    role: AIMessageRole
    message: str
    model: Optional[str] = None
    token_usage: Dict[str, Any] = Field(default_factory=dict)
    status: str
    error_category: Optional[str] = None
    created_at: datetime


class AIDoubtSessionSummaryOut(BaseModel):
    id: uuid.UUID
    title: str
    subject_id: uuid.UUID
    subject_name: str
    chapter_id: Optional[uuid.UUID] = None
    chapter_title: Optional[str] = None
    concept_id: Optional[uuid.UUID] = None
    concept_title: Optional[str] = None
    message_count: int = 0
    created_at: datetime
    updated_at: datetime


class AIDoubtSessionDetailOut(BaseModel):
    session: AIDoubtSessionSummaryOut
    messages: List[AIDoubtMessageOut]
    suggested_prompts: List[str]


class AIDoubtSendMessageOut(BaseModel):
    session_id: uuid.UUID
    session_title: str
    student_message: AIDoubtMessageOut
    assistant_message: AIDoubtMessageOut
    rate_limit_remaining: int


class AdminAISubjectUsageOut(BaseModel):
    subject_id: uuid.UUID
    subject_name: str
    sessions_count: int
    messages_count: int


class AdminAIChapterUsageOut(BaseModel):
    chapter_id: Optional[uuid.UUID] = None
    chapter_title: str
    subject_name: str
    sessions_count: int
    messages_count: int


class AdminAIAnalyticsOut(BaseModel):
    total_sessions: int
    total_messages: int
    student_messages: int
    assistant_messages: int
    api_errors_count: int
    quota_failures_count: int
    error_breakdown: Dict[str, int]
    total_prompt_tokens: int
    total_candidates_tokens: int
    total_tokens: int
    estimated_cost_usd: float
    usage_by_subject: List[AdminAISubjectUsageOut]
    usage_by_chapter: List[AdminAIChapterUsageOut]
