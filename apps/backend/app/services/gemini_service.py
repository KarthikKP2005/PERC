from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Protocol
import json
import logging

from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types
from pydantic import BaseModel, Field

from app.core.config import Settings

logger = logging.getLogger("perc.ai_doubt")


@dataclass
class GeminiResponse:
    text: str
    model: str
    token_usage: Dict[str, Any]


class GeminiProviderError(Exception):
    """Sanitized provider exception surfaced cleanly to service & HTTP layers."""

    def __init__(self, status_code: int, error_category: str, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.error_category = error_category
        self.detail = detail


class AIDoubtProvider(Protocol):
    def generate_reply(
        self,
        system_instruction: str,
        history: List[Dict[str, str]],
        user_message: str,
    ) -> GeminiResponse: ...


def build_cbse_tutor_system_prompt(
    class_name: str,
    subject_name: str,
    chapter_title: Optional[str] = None,
    concept_title: Optional[str] = None,
    grounding_notes: Optional[str] = None,
) -> str:
    """Build the patient CBSE Class 10 tutor system instruction with PERC grounding."""
    context_lines = [
        f"- Student Class: {class_name}",
        f"- Subject: {subject_name}",
    ]
    if chapter_title:
        context_lines.append(f"- Chapter: {chapter_title}")
    if concept_title:
        context_lines.append(f"- Concept/Topic: {concept_title}")

    grounding_block = (
        f"\nApproved PERC Learning Content (use as primary grounding; do not invent textbook citations):\n{grounding_notes}"
        if grounding_notes
        else "\nNo concept-specific notes were attached; rely carefully on standard CBSE Class 10 concepts and state uncertainty if needed."
    )

    return (
        "You are PERC AI Doubt Assistant, a friendly, patient educational AI tutor for CBSE Class 10 students.\n"
        "Strict pedagogical and safety rules:\n"
        "1. Use clear, age-appropriate language suitable for a Class 10 student.\n"
        "2. Explain difficult ideas in simple steps before introducing formal notation.\n"
        "3. Break Mathematics derivations/numericals and Science equations/reactions into numbered steps.\n"
        "4. Include concrete worked examples when helpful and encourage conceptual understanding over rote memorization.\n"
        "5. If a student asks for hints instead of the full answer, give progressive hints first.\n"
        "6. Never pretend to know an answer when uncertain; clearly say what is uncertain.\n"
        "7. If a question is outside CBSE Class 10 Mathematics or Science (or outside the active chapter context), politely point that out and guide the student back or suggest asking their teacher.\n"
        "8. Never present yourself as a human teacher, and never claim that AI answers are guaranteed 100% error-free.\n"
        "9. Never invent page numbers, NCERT exercise numbers, or external textbook references not explicitly provided below.\n\n"
        "Current Academic Context:\n"
        + "\n".join(context_lines)
        + grounding_block
    )


class GoogleGenAIDoubtProvider:
    """Isolated Google Gen AI SDK wrapper (keeps Gemini details decoupled from core app)."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.model = settings.gemini_model or "gemini-3.1-flash-lite"

    def generate_reply(
        self,
        system_instruction: str,
        history: List[Dict[str, str]],
        user_message: str,
    ) -> GeminiResponse:
        api_key = (self.settings.gemini_api_key or "").strip()
        if not api_key:
            raise GeminiProviderError(
                status_code=503,
                error_category="not_configured",
                detail="AI Doubt Session is not configured yet (missing backend GEMINI_API_KEY). Ask your teacher using Topic Doubt Clearance.",
            )

        timeout_ms = max(5, int(self.settings.gemini_timeout_seconds)) * 1000
        contents: List[genai_types.Content] = []
        for turn in history:
            role = "model" if turn["role"] == "assistant" else "user"
            contents.append(
                genai_types.Content(
                    role=role,
                    parts=[genai_types.Part.from_text(text=turn["message"])],
                )
            )
        contents.append(
            genai_types.Content(
                role="user",
                parts=[genai_types.Part.from_text(text=user_message)],
            )
        )

        try:
            client = genai.Client(
                api_key=api_key,
                http_options=genai_types.HttpOptions(timeout=timeout_ms),
            )
            response = client.models.generate_content(
                model=self.model,
                contents=contents,
                config=genai_types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.4,
                    max_output_tokens=1024,
                ),
            )
        except genai_errors.APIError as exc:
            code = getattr(exc, "code", None)
            logger.warning("Gemini APIError (status=%s) for model=%s", code, self.model)
            if code == 429:
                raise GeminiProviderError(
                    status_code=429,
                    error_category="quota_exceeded",
                    detail="AI Doubt Tutor rate limit or quota reached right now. Please retry shortly or escalate this doubt to your teacher.",
                ) from exc
            if code in (404, 400):
                raise GeminiProviderError(
                    status_code=503,
                    error_category="model_unavailable",
                    detail="Configured AI model is currently unavailable. Please contact your admin or ask your teacher.",
                ) from exc
            if code in (408, 504):
                raise GeminiProviderError(
                    status_code=504,
                    error_category="timeout",
                    detail="AI Doubt Tutor timed out. Please retry with a shorter question.",
                ) from exc
            raise GeminiProviderError(
                status_code=502,
                error_category="provider_error",
                detail="AI Doubt Tutor encountered an upstream service error. Please retry.",
            ) from exc
        except TimeoutError as exc:
            logger.warning("Gemini request timed out for model=%s", self.model)
            raise GeminiProviderError(
                status_code=504,
                error_category="timeout",
                detail="AI Doubt Tutor timed out. Please retry with a shorter question.",
            ) from exc
        except Exception as exc:
            msg = str(exc).lower()
            if "timeout" in msg or "timed out" in msg:
                logger.warning("Gemini transport timeout for model=%s", self.model)
                raise GeminiProviderError(
                    status_code=504,
                    error_category="timeout",
                    detail="AI Doubt Tutor timed out. Please retry shortly.",
                ) from exc
            logger.warning("Gemini provider failure for model=%s (%s)", self.model, type(exc).__name__)
            raise GeminiProviderError(
                status_code=502,
                error_category="provider_error",
                detail="Unable to reach AI Doubt Tutor right now. Please retry or ask your teacher.",
            ) from exc

        reply_text = (getattr(response, "text", None) or "").strip()
        if not reply_text:
            raise GeminiProviderError(
                status_code=502,
                error_category="empty_response",
                detail="AI Doubt Tutor returned an empty reply. Please rephrase and retry.",
            )

        usage_meta = getattr(response, "usage_metadata", None)
        token_usage: Dict[str, Any] = {}
        if usage_meta is not None:
            prompt_t = getattr(usage_meta, "prompt_token_count", None)
            cand_t = getattr(usage_meta, "candidates_token_count", None)
            total_t = getattr(usage_meta, "total_token_count", None)
            if prompt_t is not None:
                token_usage["prompt_tokens"] = int(prompt_t)
            if cand_t is not None:
                token_usage["candidates_tokens"] = int(cand_t)
            if total_t is not None:
                token_usage["total_tokens"] = int(total_t)

        return GeminiResponse(text=reply_text, model=self.model, token_usage=token_usage)


def get_ai_doubt_provider(settings: Settings) -> AIDoubtProvider:
    return GoogleGenAIDoubtProvider(settings)


# ------------------------------------------------------------------------------
# Admin-Only AI Question Bank Generator (Dedicated GEMINI_QUESTION_GEN_API_KEY)
# ------------------------------------------------------------------------------
class _GeneratedOptionSchema(BaseModel):
    option_label: str = Field(description="Single letter option label: A, B, C, or D")
    option_text: str = Field(description="Clear option choice text")
    is_correct: bool = Field(description="True only for the single right option")


class _GeneratedQuestionSchema(BaseModel):
    prompt: str = Field(description="Clear CBSE Class 10 question prompt")
    options: List[_GeneratedOptionSchema] = Field(
        default_factory=list,
        description="Four options A-D for MCQ questions; empty list for numerical/subjective",
    )
    numeric_answer: Optional[float] = Field(
        default=None,
        description="Exact numeric answer when question_type is numerical; null otherwise",
    )
    short_solution: str = Field(
        description="Concise, step-by-step short solution/explanation for the student"
    )
    marks: float = Field(default=1.0, description="Suggested marks (1.0 for easy/MCQ, 2.0-3.0 otherwise)")


class _GeneratedQuestionBatchSchema(BaseModel):
    questions: List[_GeneratedQuestionSchema]


@dataclass
class GeneratedQuestionResult:
    questions: List[Dict[str, Any]]
    model: str
    token_usage: Dict[str, Any]


class AIQuestionGenerator(Protocol):
    def generate_questions(
        self,
        subject_name: str,
        chapter_title: str,
        concept_title: str,
        grounding_text: str,
        question_type: str,
        difficulty: str,
        count: int,
    ) -> GeneratedQuestionResult: ...


class GoogleGenAIQuestionGenerator:
    """Isolated Admin-only Gemini Question Bank generator using dedicated key."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.model = settings.gemini_model or "gemini-3.1-flash-lite"

    def generate_questions(
        self,
        subject_name: str,
        chapter_title: str,
        concept_title: str,
        grounding_text: str,
        question_type: str,
        difficulty: str,
        count: int,
    ) -> GeneratedQuestionResult:
        api_key = (self.settings.gemini_question_gen_api_key or "").strip()
        if not api_key:
            raise GeminiProviderError(
                status_code=503,
                error_category="not_configured",
                detail="Admin AI Question Generator is not configured (missing GEMINI_QUESTION_GEN_API_KEY).",
            )

        timeout_ms = max(10, int(self.settings.gemini_timeout_seconds)) * 1000
        system_instruction = (
            "You are an expert CBSE Class 10 Assessment Author.\n"
            f"Generate exactly {count} high-quality {difficulty} difficulty {question_type.upper()} question(s) "
            f"for Subject: {subject_name}, Chapter: {chapter_title}, Concept: {concept_title}.\n"
            "Rules:\n"
            "1. Stay strictly aligned with CBSE Class 10 syllabus and the provided PERC concept notes.\n"
            "2. For 'mcq', always include 4 distinct options labeled A, B, C, D with EXACTLY ONE option having is_correct=true.\n"
            "3. For 'numerical', leave options empty and set numeric_answer to a clean number.\n"
            "4. For 'subjective', leave options empty and numeric_answer null.\n"
            "5. Always include 'short_solution' explaining how to reach the answer clearly in 2-4 brief steps.\n"
        )
        user_prompt = (
            f"Concept Notes:\n{grounding_text or concept_title}\n\n"
            f"Generate {count} {difficulty} {question_type} question(s) with options (if MCQ) and a short solution for each."
        )

        try:
            client = genai.Client(
                api_key=api_key,
                http_options=genai_types.HttpOptions(timeout=timeout_ms),
            )
            response = client.models.generate_content(
                model=self.model,
                contents=user_prompt,
                config=genai_types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.5,
                    max_output_tokens=2048,
                    response_mime_type="application/json",
                    response_schema=_GeneratedQuestionBatchSchema,
                ),
            )
        except genai_errors.APIError as exc:
            code = getattr(exc, "code", None)
            logger.warning("Gemini QuestionGen APIError (status=%s) for model=%s", code, self.model)
            if code == 429:
                raise GeminiProviderError(
                    status_code=429,
                    error_category="quota_exceeded",
                    detail="Question Generator Gemini quota/rate limit reached. Retry shortly.",
                ) from exc
            if code in (404, 400):
                raise GeminiProviderError(
                    status_code=503,
                    error_category="model_unavailable",
                    detail="Configured AI model is unavailable for Question Generator.",
                ) from exc
            raise GeminiProviderError(
                status_code=502,
                error_category="provider_error",
                detail="Upstream AI error while generating questions.",
            ) from exc
        except Exception as exc:
            logger.warning("Gemini QuestionGen failure (%s)", type(exc).__name__)
            raise GeminiProviderError(
                status_code=502,
                error_category="provider_error",
                detail="Unable to generate questions right now. Please retry.",
            ) from exc

        raw_text = (getattr(response, "text", None) or "").strip()
        if not raw_text:
            raise GeminiProviderError(
                status_code=502,
                error_category="empty_response",
                detail="Gemini returned empty question output.",
            )
        try:
            parsed = _GeneratedQuestionBatchSchema.model_validate(json.loads(raw_text))
        except Exception as exc:
            raise GeminiProviderError(
                status_code=502,
                error_category="invalid_schema",
                detail="AI returned malformed question JSON. Please retry.",
            ) from exc

        usage_meta = getattr(response, "usage_metadata", None)
        token_usage: Dict[str, Any] = {}
        if usage_meta is not None:
            for src, dst in (
                ("prompt_token_count", "prompt_tokens"),
                ("candidates_token_count", "candidates_tokens"),
                ("total_token_count", "total_tokens"),
            ):
                val = getattr(usage_meta, src, None)
                if val is not None:
                    token_usage[dst] = int(val)

        return GeneratedQuestionResult(
            questions=[q.model_dump() for q in parsed.questions],
            model=self.model,
            token_usage=token_usage,
        )


def get_question_gen_provider(settings: Settings) -> AIQuestionGenerator:
    return GoogleGenAIQuestionGenerator(settings)
