"""
Interview Prep Agent API
Stateless design: the frontend holds the conversation history and sends it
back with each request. This means it survives server restarts/cold starts
on free hosting tiers, and needs no database.
"""
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict

from app.roles import ROLE_CATEGORIES
from app.groq_client import call_groq_json, GroqError
from app.prompts import build_question_prompt, build_feedback_prompt, build_final_report_prompt

TOTAL_QUESTIONS = 6

app = FastAPI(
    title="Interview Prep Agent API",
    description="Runs an adaptive mock interview across any job role with structured, honest feedback.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class HistoryItem(BaseModel):
    question: str
    answer: str
    feedback: Optional[Dict] = None


class StartRequest(BaseModel):
    role: str
    job_description: Optional[str] = None


class TurnRequest(BaseModel):
    role: str
    job_description: Optional[str] = None
    history: List[HistoryItem]
    current_answer: str


@app.get("/")
def root():
    return {"status": "ok", "message": "Interview Prep Agent API is running"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/api/roles")
def get_roles():
    return {"categories": ROLE_CATEGORIES, "total_questions": TOTAL_QUESTIONS}


@app.post("/api/interview/start")
def start_interview(req: StartRequest):
    if not req.role.strip():
        raise HTTPException(status_code=400, detail="Role is required.")

    messages = build_question_prompt(req.role, req.job_description, [], 1, TOTAL_QUESTIONS)
    try:
        result = call_groq_json(messages)
    except GroqError as e:
        raise HTTPException(status_code=502, detail=str(e))

    question = result.get("question")
    if not question:
        raise HTTPException(status_code=502, detail="Model didn't return a question.")

    return {"question": question, "question_number": 1, "total_questions": TOTAL_QUESTIONS}


@app.post("/api/interview/turn")
def interview_turn(req: TurnRequest):
    if not req.history and not req.current_answer:
        raise HTTPException(status_code=400, detail="Nothing to evaluate.")

    # The last question is either the first question ever asked (if history is
    # empty, current_answer answers the very first question passed via history[0]... )
    # For simplicity the frontend always includes the just-answered question as
    # the last item in history WITHOUT feedback, and current_answer duplicated there.
    if not req.history:
        raise HTTPException(status_code=400, detail="History must include the question being answered.")

    last_item = req.history[-1]
    question_being_answered = last_item.question
    answer = req.current_answer or last_item.answer

    # 1. Evaluate the answer just given
    feedback_messages = build_feedback_prompt(req.role, question_being_answered, answer)
    try:
        feedback = call_groq_json(feedback_messages)
    except GroqError as e:
        raise HTTPException(status_code=502, detail=str(e))

    answered_count = len(req.history)
    is_complete = answered_count >= TOTAL_QUESTIONS

    response = {
        "feedback": feedback,
        "is_complete": is_complete,
        "question_number": answered_count,
        "total_questions": TOTAL_QUESTIONS,
    }

    if is_complete:
        # 2. Build the final report instead of a next question
        full_history = [h.dict() for h in req.history]
        full_history[-1]["feedback"] = feedback
        report_messages = build_final_report_prompt(req.role, full_history)
        try:
            report = call_groq_json(report_messages)
        except GroqError as e:
            raise HTTPException(status_code=502, detail=str(e))
        response["final_report"] = report
    else:
        # 2. Generate the next question
        prior_qs = [{"question": h.question} for h in req.history]
        question_messages = build_question_prompt(
            req.role, req.job_description, prior_qs, answered_count + 1, TOTAL_QUESTIONS
        )
        try:
            q_result = call_groq_json(question_messages)
        except GroqError as e:
            raise HTTPException(status_code=502, detail=str(e))
        response["next_question"] = q_result.get("question")

    return response
