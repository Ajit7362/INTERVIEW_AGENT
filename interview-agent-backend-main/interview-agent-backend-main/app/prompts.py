"""
Prompt construction for the Interview Prep Agent.
Kept separate from the API layer so the prompts can be tuned independently.
"""
from typing import List, Dict, Optional

SYSTEM_PERSONA = """You are an experienced, fair, and encouraging interview coach with 15+ years \
of hiring experience across engineering, product, business, and finance roles. You conduct \
realistic mock interviews and give specific, actionable feedback — never generic praise or \
generic criticism. You adapt your questions and evaluation to the exact role you're told."""


def build_question_prompt(
    role: str,
    job_description: Optional[str],
    history: List[Dict],
    question_number: int,
    total_questions: int,
) -> List[Dict]:
    """Builds the message list for generating the next interview question."""
    jd_context = f"\n\nJob description context:\n{job_description}" if job_description else ""

    history_text = ""
    if history:
        history_text = "\n\nQuestions asked so far (do not repeat these or very similar ones):\n"
        for h in history:
            history_text += f"- {h['question']}\n"

    difficulty_guidance = (
        "This is an early question — keep it approachable and foundational."
        if question_number <= 2
        else "This is a later question — make it more specific, scenario-based, or probing."
    )

    user_prompt = f"""Generate interview question #{question_number} of {total_questions} for a \
candidate interviewing for: {role}.{jd_context}{history_text}

{difficulty_guidance}
Mix technical/role-specific questions with 1-2 behavioral questions across the full interview.
Ask ONE question only. Keep it realistic — the kind an actual interviewer would ask, not a \
textbook definition question.

Respond in JSON: {{"question": "the question text"}}"""

    return [
        {"role": "system", "content": SYSTEM_PERSONA},
        {"role": "user", "content": user_prompt},
    ]


def build_feedback_prompt(role: str, question: str, answer: str) -> List[Dict]:
    """Builds the message list for evaluating a single answer."""
    user_prompt = f"""The candidate is interviewing for: {role}.

Question asked: "{question}"

Candidate's answer: "{answer}"

Evaluate this answer as an interviewer would. Be specific and reference what they actually said.
If the answer is very short, off-topic, or a non-answer, say so honestly rather than inflating it.

Respond in JSON with this exact shape:
{{
  "score": <integer 0-10>,
  "strengths": ["specific strength 1", "specific strength 2"],
  "improvements": ["specific, actionable improvement 1", "specific improvement 2"],
  "one_line_verdict": "one honest sentence summarizing how this answer would land"
}}
If there are no real strengths, return an empty list for strengths rather than inventing one."""

    return [
        {"role": "system", "content": SYSTEM_PERSONA},
        {"role": "user", "content": user_prompt},
    ]


def build_final_report_prompt(role: str, history: List[Dict]) -> List[Dict]:
    """Builds the message list for the end-of-interview summary report."""
    transcript = ""
    for i, h in enumerate(history, 1):
        score = h.get("feedback", {}).get("score", "N/A") if h.get("feedback") else "N/A"
        transcript += f"\nQ{i}: {h['question']}\nA{i}: {h['answer']}\nScore: {score}/10\n"

    user_prompt = f"""Here is a complete mock interview transcript for a {role} candidate:
{transcript}

Write a final performance summary as an interviewer's closing assessment.

Respond in JSON with this exact shape:
{{
  "overall_score": <integer 0-100>,
  "readiness_verdict": "one of: Not ready yet / Getting there / Interview ready / Strong performer",
  "top_strengths": ["strength 1", "strength 2", "strength 3"],
  "priority_improvements": ["improvement 1", "improvement 2", "improvement 3"],
  "summary": "2-3 sentence honest overall assessment, written directly to the candidate"
}}"""

    return [
        {"role": "system", "content": SYSTEM_PERSONA},
        {"role": "user", "content": user_prompt},
    ]
