import streamlit as st
import tempfile

from resume_parser import extract_resume_text, parse_resume_profile
from skill_extractor import get_all_skills
from rag import create_vector_store, generate_interview_questions, generate_followup
from evaluator import evaluate_answer_structured, generate_final_report

st.set_page_config(
    page_title="InterviewGPT",
    page_icon="🤖",
    layout="wide"
)


# keep all session variables in one place so nothing breaks on rerun
def init_session():
    defaults = {
        "stage": "upload",
        "profile": None,
        "skills": [],
        "questions": [],
        "current_q": 0,
        "session_data": [],
        "vectordb": None,
        "awaiting_followup": False,
        "followup_question": None,
        "last_score": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


init_session()

st.title("🤖 InterviewGPT")
st.caption("AI Interview Coach — Personalized | RAG-Powered | Groq")
st.markdown("---")


# ── Upload Resume ─────────────────────────────────────────────────────────────

if st.session_state.stage == "upload":
    st.header("Step 1: Upload Your Resume")

    resume = st.file_uploader("Resume PDF", type=["pdf"])

    if resume:
        # save to temp file because pdfplumber needs a path
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(resume.read())
            path = tmp.name

        with st.spinner("Analyzing resume..."):
            text = extract_resume_text(path)
            profile = parse_resume_profile(text)
            skills = get_all_skills(profile)

        st.session_state.profile = profile
        st.session_state.skills = skills

        col1, col2 = st.columns(2)

        with col1:
            name = profile.get("name") or "Candidate"
            st.subheader(f"Hello, {name}")
            st.write(f"**Domain:** {profile.get('domain') or 'N/A'}")
            st.write(f"**Experience:** {profile.get('experience_years', 0)} years")
            st.write(f"**Education:** {profile.get('education') or 'N/A'}")
            st.write(f"**Recent Role:** {profile.get('recent_job_title') or 'N/A'}")

        with col2:
            st.subheader("Extracted Skills")
            if skills:
                st.write(", ".join(skills))
            else:
                st.warning("No skills detected. Questions will be general.")

            if profile.get("projects"):
                st.subheader("Projects Detected")
                for proj in profile["projects"][:3]:
                    st.write(f"• {proj}")

        st.markdown("---")
        if st.button("Continue →", type="primary"):
            st.session_state.stage = "configure"
            st.rerun()


# ── Configure Interview ───────────────────────────────────────────────────────

elif st.session_state.stage == "configure":
    st.header("Step 2: Configure Your Interview")

    profile = st.session_state.profile

    col1, col2 = st.columns(2)

    with col1:
        job_role = st.text_input(
            "Target Job Role",
            value=profile.get("recent_job_title") or "",
            placeholder="e.g. Data Scientist, ML Engineer"
        )
        num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)

    with col2:
        st.write("**Your Skills (used for question generation):**")
        st.write(", ".join(st.session_state.skills) or "None detected")

    # optional — if user has a PDF of domain questions we use it as extra context
    with st.expander("Add Interview Questions PDF (optional knowledge base)"):
        pdf = st.file_uploader("Upload PDF", type=["pdf"], key="kb_pdf")
        if pdf and st.session_state.vectordb is None:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                tmp.write(pdf.read())
                kb_path = tmp.name
            with st.spinner("Processing knowledge base..."):
                st.session_state.vectordb = create_vector_store(kb_path)
            st.success("Knowledge base loaded.")

    st.markdown("---")

    col_back, col_start = st.columns([1, 4])
    with col_back:
        if st.button("← Back"):
            st.session_state.stage = "upload"
            st.rerun()
    with col_start:
        if st.button("Start Interview →", type="primary"):
            with st.spinner("Generating personalized questions based on your skills..."):
                questions = generate_interview_questions(
                    st.session_state.skills,
                    job_role,
                    num_questions,
                    st.session_state.vectordb
                )
            st.session_state.questions = questions
            st.session_state.current_q = 0
            st.session_state.session_data = []
            st.session_state.stage = "interview"
            st.rerun()


# ── Interview Session ─────────────────────────────────────────────────────────

elif st.session_state.stage == "interview":
    questions = st.session_state.questions
    current_q = st.session_state.current_q
    total = len(questions)

    if current_q >= total:
        st.session_state.stage = "report"
        st.rerun()

    st.progress(current_q / total, text=f"Question {current_q + 1} of {total}")

    q_data = questions[current_q]
    if isinstance(q_data, dict):
        question = q_data.get("question", "")
        q_type = q_data.get("type", "technical")
        skill_focus = q_data.get("skill_focus", "")
    else:
        # fallback if LLM returned plain string instead of dict
        question = str(q_data)
        q_type = "technical"
        skill_focus = ""

    # follow-up mode — triggered when previous answer scored below 8
    if st.session_state.awaiting_followup and st.session_state.followup_question:
        st.subheader("Follow-up")
        st.caption("Based on your previous answer, the interviewer wants to dig deeper.")
        st.info(st.session_state.followup_question)

        followup_answer = st.text_area("Your Answer", height=150, key=f"fu_{current_q}")

        col1, col2 = st.columns([2, 1])
        with col1:
            if st.button("Submit", type="primary"):
                if st.session_state.session_data:
                    st.session_state.session_data[-1]["followup"] = {
                        "question": st.session_state.followup_question,
                        "answer": followup_answer
                    }
                st.session_state.awaiting_followup = False
                st.session_state.followup_question = None
                st.session_state.current_q += 1
                st.rerun()
        with col2:
            if st.button("Skip Follow-up"):
                st.session_state.awaiting_followup = False
                st.session_state.followup_question = None
                st.session_state.current_q += 1
                st.rerun()

    else:
        st.subheader(f"Question {current_q + 1}")
        if q_type:
            badge = {"technical": "🔧", "behavioral": "🤝", "scenario": "🧩", "project": "📁", "problem-solving": "🧠"}.get(q_type, "❓")
            st.caption(f"{badge} {q_type.title()}  |  Focus: {skill_focus}")

        st.info(question)

        # show score from previous question at the top
        if st.session_state.last_score is not None:
            score = st.session_state.last_score
            if score >= 7:
                st.success(f"Previous answer scored {score}/10 — Good!")
            elif score >= 5:
                st.warning(f"Previous answer scored {score}/10 — Average")
            else:
                st.error(f"Previous answer scored {score}/10 — Needs improvement")
            st.session_state.last_score = None

        answer = st.text_area("Your Answer", height=180, key=f"ans_{current_q}", placeholder="Type your answer here...")

        col1, col2 = st.columns([4, 1])
        with col1:
            if st.button("Submit Answer", type="primary"):
                if not answer.strip():
                    st.warning("Please enter an answer before submitting.")
                else:
                    with st.spinner("Evaluating your answer..."):
                        evaluation = evaluate_answer_structured(question, answer, q_type)

                    st.session_state.session_data.append({
                        "question": question,
                        "type": q_type,
                        "skill_focus": skill_focus,
                        "answer": answer,
                        "evaluation": evaluation
                    })

                    st.session_state.last_score = evaluation.get("overall_score", 0)

                    # only ask follow-up if the answer wasn't great
                    if evaluation.get("overall_score", 10) < 8:
                        followup = generate_followup(question, answer, skill_focus)
                        if followup:
                            st.session_state.followup_question = followup
                            st.session_state.awaiting_followup = True
                            st.rerun()

                    st.session_state.current_q += 1
                    st.rerun()

        with col2:
            if st.button("Skip"):
                st.session_state.current_q += 1
                st.rerun()


# ── Final Report ──────────────────────────────────────────────────────────────

elif st.session_state.stage == "report":
    report = generate_final_report(st.session_state.session_data, st.session_state.profile)

    if not report:
        st.warning("No answers were recorded.")
        if st.button("Start Over"):
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.rerun()
    else:
        name = report["candidate_name"]
        domain = report.get("domain", "")
        exp = report.get("experience_years", 0)

        st.header(f"Interview Report — {name}")
        st.caption(f"{domain} | {exp} years experience | {report['questions_answered']} questions answered")
        st.markdown("---")

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Overall Score", f"{report['overall_score']}/10")
        col2.metric("Technical", f"{report['technical_score']}/10")
        col3.metric("Communication", f"{report['communication_score']}/10")
        col4.metric("Problem Solving", f"{report['problem_solving_score']}/10")

        st.markdown("---")

        col_a, col_b = st.columns(2)

        with col_a:
            st.subheader("Strengths")
            if report["strengths"]:
                for s in report["strengths"]:
                    st.write(f"✅ {s}")
            else:
                st.write("—")

        with col_b:
            st.subheader("Areas to Improve")
            if report["weaknesses"]:
                for w in report["weaknesses"]:
                    st.write(f"⚠️ {w}")
            else:
                st.write("—")

        if report["missing_concepts"]:
            st.subheader("Concepts to Study")
            st.write("  •  ".join(report["missing_concepts"]))

        st.markdown("---")

        with st.expander("Question-by-Question Breakdown"):
            for i, item in enumerate(st.session_state.session_data):
                e = item.get("evaluation", {})
                q_preview = item["question"][:80] + ("..." if len(item["question"]) > 80 else "")
                st.markdown(f"**Q{i+1}: {q_preview}**")
                st.caption(f"Type: {item.get('type', '—')} | Focus: {item.get('skill_focus', '—')}")

                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Technical", f"{e.get('technical_score', '—')}/10")
                c2.metric("Communication", f"{e.get('communication_score', '—')}/10")
                c3.metric("Problem Solving", f"{e.get('problem_solving_score', '—')}/10")
                c4.metric("Overall", f"{e.get('overall_score', '—')}/10")

                rec = e.get("recommendation", "")
                if rec == "Strong":
                    st.success(f"Recommendation: {rec}")
                elif rec == "Needs Improvement":
                    st.error(f"Recommendation: {rec}")
                else:
                    st.warning(f"Recommendation: {rec}")

                if e.get("improved_answer"):
                    st.write("**Suggested Answer:**")
                    st.write(e["improved_answer"])

                if item.get("followup"):
                    st.write("**Follow-up asked:**", item["followup"]["question"])
                    st.write("**Your follow-up answer:**", item["followup"]["answer"])

                st.markdown("---")

        if st.button("Start New Interview", type="primary"):
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.rerun()
