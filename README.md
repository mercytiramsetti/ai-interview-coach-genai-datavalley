# InterviewGPT — AI Interview Coach

A personalized AI-powered interview coaching application built with Streamlit, RAG, and Groq. Upload your resume and get interview questions tailored to your actual skills, with real-time evaluation and a detailed performance report at the end.

---

## Features

- Resume parsing using LLM to extract skills, experience, projects, and domain
- Personalized question generation based on candidate's skill profile
- Mix of question types — technical, behavioral, scenario, project, problem-solving
- Follow-up questions triggered when an answer needs more depth
- Multi-parameter scoring — technical, communication, problem-solving
- Final performance report with strengths, weaknesses, and concepts to study

---

## Tech Stack

| Layer | Tools |
|---|---|
| Frontend | Streamlit |
| LLM | Groq (Llama 3.3 70B) |
| RAG | LangChain + ChromaDB |
| Embeddings | HuggingFace `all-MiniLM-L6-v2` |
| PDF Parsing | pdfplumber |

---

## Project Structure

```
├── app.py               # Streamlit UI — 4-stage interview flow
├── resume_parser.py     # PDF text extraction + LLM profile parsing
├── skill_extractor.py   # Flattens profile into a skill list
├── rag.py               # Question generation and follow-up logic
├── evaluator.py         # Answer scoring and final report generation
├── config.py            # API key and model config
├── req.txt              # Dependencies
```

---

## Setup

**1. Clone the repo and create a virtual environment**
```bash
git clone <repo-url>
cd Gen_AI_Project_Datavalley

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

**2. Install dependencies**
```bash
pip install -r req.txt
```

**3. Add your Groq API key**

This project requires a Groq API key to run. You can get one for free at [console.groq.com](https://console.groq.com).

Once you have it, set it as an environment variable:
```bash
export GROQ_API_KEY=your_key_here       # Mac/Linux
set GROQ_API_KEY=your_key_here          # Windows
```

Or open `config.py` and paste it directly:
```python
GROQ_API_KEY = "your_key_here"
```

> If you don't have a key and want to test this project, feel free to reach out at **mercythiramsetti@gmail.com**

**4. Run the app**
```bash
streamlit run app.py
```

Opens at `http://localhost:8501`

---

## How to Use

**Step 1 — Upload Resume**
Upload your resume as a PDF. The system extracts your name, skills, experience, education, and projects automatically.

**Step 2 — Configure**
Set your target job role and how many questions you want (3–10). Optionally upload an interview questions PDF to use as a knowledge base.

**Step 3 — Interview**
Answer each question in the text box. If your answer scores below 8/10, a follow-up question is generated to probe deeper — just like a real interview.

**Step 4 — Report**
After all questions, get a full performance report with scores across four parameters and a question-by-question breakdown with suggested answers.

---

## System Workflow

```
Resume PDF
    │
    ▼
Resume Parser (pdfplumber + Groq LLM)
    │  extracts: skills, experience, domain, projects
    ▼
Skill Extractor
    │  builds: flat skill list for querying
    ▼
RAG Question Generator (LangChain + ChromaDB + Groq)
    │  generates: personalized questions by type
    ▼
Interview Session (Streamlit)
    │  one question at a time, follow-ups on weak answers
    ▼
Answer Evaluator (Groq LLM)
    │  scores: technical, communication, problem-solving
    ▼
Final Report
    scores + strengths + weaknesses + suggested answers
```

---

## Author

**Thiramsetti Mercy**
B.Tech — Electronics and Communication Engineering (2023–2027)
Aditya College of Engineering & Technology

📧 mercythiramsetti@gmail.com

---

*Internship Project — Datavalley*
