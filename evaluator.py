from groq import Groq
import json
from config import GROQ_API_KEY, GROQ_MODEL

client = Groq(api_key=GROQ_API_KEY)


def evaluate_answer(question, answer):
    prompt = f"""You are a Senior Technical Interviewer.

Interview Question:
{question}

Candidate Answer:
{answer}

Evaluate the answer and provide:

1. Technical Score (out of 10)
2. Communication Score (out of 10)
3. Strengths
4. Weaknesses
5. Missing Concepts
6. Improved Answer
7. Final Recommendation

Provide detailed feedback.
"""
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {
                "role": "system",
                "content": "You are an expert interviewer specializing in Python, SQL, Machine Learning, Deep Learning, NLP, Generative AI, RAG, and LangChain. Provide professional interview feedback."
            },
            {"role": "user", "content": prompt}
        ],
        temperature=0.2,
        max_tokens=1500
    )
    return response.choices[0].message.content


def evaluate_answer_structured(question, answer, question_type="technical"):
    # returns scores as a dict so we can use them in the report
    prompt = f"""Evaluate this interview answer and return only a JSON object.

Question type: {question_type}
Question: {question}
Candidate answer: {answer}

Return this JSON exactly:
{{
    "technical_score": <integer 0-10>,
    "communication_score": <integer 0-10>,
    "problem_solving_score": <integer 0-10>,
    "overall_score": <integer 0-10>,
    "strengths": ["...", "..."],
    "weaknesses": ["...", "..."],
    "missing_concepts": ["...", "..."],
    "improved_answer": "...",
    "recommendation": "Strong" or "Average" or "Needs Improvement"
}}

Be objective and strict. Return only the JSON."""

    try:
        resp = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert technical interviewer. Return structured JSON evaluation only."
                },
                {"role": "user", "content": prompt}
            ],
            temperature=0.2,
            max_tokens=800
        )
        content = resp.choices[0].message.content
        # same trick — slice out the JSON in case model adds extra words
        start = content.find("{")
        end = content.rfind("}") + 1
        return json.loads(content[start:end])
    except Exception:
        return {
            "technical_score": 5,
            "communication_score": 5,
            "problem_solving_score": 5,
            "overall_score": 5,
            "strengths": [],
            "weaknesses": [],
            "missing_concepts": [],
            "improved_answer": "",
            "recommendation": "Average"
        }


def generate_final_report(session_data, profile):
    evaluations = [s["evaluation"] for s in session_data if s.get("evaluation")]
    if not evaluations:
        return None

    # average all scores across questions
    def avg(key):
        return round(sum(e.get(key, 0) for e in evaluations) / len(evaluations), 1)

    all_strengths, all_weaknesses, all_missing = [], [], []
    for e in evaluations:
        all_strengths.extend(e.get("strengths", []))
        all_weaknesses.extend(e.get("weaknesses", []))
        all_missing.extend(e.get("missing_concepts", []))

    return {
        "candidate_name": profile.get("name", "Candidate"),
        "domain": profile.get("domain", ""),
        "experience_years": profile.get("experience_years", 0),
        "technical_score": avg("technical_score"),
        "communication_score": avg("communication_score"),
        "problem_solving_score": avg("problem_solving_score"),
        "overall_score": avg("overall_score"),
        "strengths": list(dict.fromkeys(all_strengths))[:5],
        "weaknesses": list(dict.fromkeys(all_weaknesses))[:5],
        "missing_concepts": list(dict.fromkeys(all_missing))[:5],
        "questions_answered": len(evaluations),
        "per_question": session_data
    }
