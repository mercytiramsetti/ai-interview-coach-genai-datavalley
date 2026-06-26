def get_all_skills(profile):
    all_skills = set()
    for key in ["skills", "programming_languages", "frameworks", "tools", "databases"]:
        all_skills.update(profile.get(key, []))
    return [s for s in all_skills if s]


def extract_skills(text):
    SKILLS = [
        "python", "sql", "machine learning", "deep learning", "nlp",
        "pandas", "numpy", "tensorflow", "pytorch", "langchain", "rag", "openai"
    ]
    text = text.lower()
    return list({skill for skill in SKILLS if skill in text})
