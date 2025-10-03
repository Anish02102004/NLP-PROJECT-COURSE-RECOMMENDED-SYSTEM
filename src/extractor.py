from pdfminer.high_level import extract_text

# A simple skill keyword list (can be expanded or loaded from external)
SKILL_KEYWORDS = [
    "python", "java", "c++", "machine learning", "data science", "sql",
    "javascript", "html", "css", "aws", "docker", "kubernetes"
]

def extract_text_from_pdf(pdf_path: str) -> str:
    text = extract_text(pdf_path)
    return text.lower()  # lowercase for easier matching

def extract_skills(text: str) -> list:
    skills_found = []
    for skill in SKILL_KEYWORDS:
        if skill in text:
            skills_found.append(skill)
    return skills_found
