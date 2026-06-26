from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from groq import Groq
import json
import random
from config import GROQ_API_KEY, GROQ_MODEL

client = Groq(api_key=GROQ_API_KEY)


def create_vector_store(pdf_file):
    loader = PyPDFLoader(pdf_file)
    docs = loader.load()

    # chunk size 500 works well for interview question PDFs
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_documents(docs)

    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )
    return Chroma.from_documents(documents=chunks, embedding=embeddings)


def generate_question(vectordb):
    docs = vectordb.similarity_search("technical interview questions", k=10)
    questions = []
    for doc in docs:
        for line in doc.page_content.split("?"):
            line = line.strip()
            if len(line) > 5:
                questions.append(line + "?")
    questions = list(set(questions))
    return random.choice(questions) if questions else "No question found."


def generate_interview_questions(skills, job_role, num_questions=5, vectordb=None):
    context = ""
    # if a PDF knowledge base was uploaded, use skills to pull relevant chunks
    if vectordb and skills:
        docs = vectordb.similarity_search(" ".join(skills[:5]), k=5)
        context = "\n".join(d.page_content for d in docs)

    skills_str = ", ".join(skills) if skills else "general software development"
    role_line = "Job role: " + job_role if job_role else ""
    context_line = "Additional context:\n" + context if context else ""

    prompt = f"""Generate exactly {num_questions} interview questions for a candidate with these skills: {skills_str}.
{role_line}
{context_line}

Return a JSON array only, no other text:
[
  {{"question": "...", "type": "technical", "skill_focus": "..."}},
  {{"question": "...", "type": "behavioral", "skill_focus": "..."}},
  {{"question": "...", "type": "scenario", "skill_focus": "..."}},
  {{"question": "...", "type": "project", "skill_focus": "..."}},
  {{"question": "...", "type": "problem-solving", "skill_focus": "..."}}
]

Types to include: technical, behavioral, scenario, project, problem-solving.
Make every question specific to the candidate's actual skill set."""

    try:
        resp = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=1200
        )
        content = resp.choices[0].message.content
        # slice out just the JSON array in case model adds extra text
        start = content.find("[")
        end = content.rfind("]") + 1
        return json.loads(content[start:end])
    except Exception:
        fallback_skill = skills[0] if skills else "software development"
        return [{"question": f"Tell me about your experience with {fallback_skill}.", "type": "technical", "skill_focus": fallback_skill}]


def generate_followup(question, answer, skill_focus):
    prompt = f"""Based on this interview exchange, generate one short follow-up question to probe deeper.

Question: {question}
Answer: {answer}
Skill focus: {skill_focus}

Return only the follow-up question, no explanation."""

    try:
        resp = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.6,
            max_tokens=150
        )
        return resp.choices[0].message.content.strip()
    except Exception:
        return None
