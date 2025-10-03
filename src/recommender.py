import os
import pandas as pd
from datasets import load_dataset

# Optional: Synonyms for better matching
SKILL_SYNONYMS = {
    "aws": ["amazon web services"],
    "ml": ["machine learning"],
    "ai": ["artificial intelligence"],
    "js": ["javascript"],
    "html5": ["html"],
    "css3": ["css"]
}
#RULE BASED APPROACH 

def load_courses(csv_path="data/courses.csv"):
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Courses file not found at: {csv_path}")

    df = pd.read_csv(csv_path)
    required_cols = {"course_title", "subject", "url"}
    if not required_cols.issubset(df.columns):
        raise ValueError(f"CSV must contain columns: {required_cols}")

    # Lowercase for case-insensitive matching
    df["course_title"] = df["course_title"].astype(str).str.lower()
    df["subject"] = df["subject"].astype(str).str.lower()
    return df

def load_role_skill_mapping():
    dataset = load_dataset("NxtGenIntern/job_titles_and_descriptions", split="train")
    df = pd.DataFrame(dataset)

    print("DEBUG: Columns in job titles dataset:", df.columns.tolist())

    # Rename columns to expected names
    if "Job Title" in df.columns and "Skills" in df.columns:
        df.rename(columns={"Job Title": "job_role", "Skills": "required_skills"}, inplace=True)
    else:
        raise ValueError(f"Unexpected dataset columns: {df.columns.tolist()}")

    df["job_role"] = df["job_role"].astype(str).str.lower()
    df["required_skills"] = df["required_skills"].astype(str)
    return df[["job_role", "required_skills"]]

def expand_with_synonyms(skills):
    expanded = set(skills)
    for skill in skills:
        if skill in SKILL_SYNONYMS:
            expanded.update(SKILL_SYNONYMS[skill])
    return expanded

def recommend_courses(user_role, missing_skills, courses_df):
    user_role = user_role.lower().strip()
    expanded_skills = expand_with_synonyms({s.lower().strip() for s in missing_skills})

    recommended = []
    for _, row in courses_df.iterrows():
        title = row["course_title"]
        subject = row["subject"]
        url = row["url"]

        skill_match = any(skill in title or skill in subject for skill in expanded_skills)
        role_match = any(word in title or word in subject for word in user_role.split())

        if skill_match or (not missing_skills and role_match):
            recommended.append({
                "course_name": row["course_title"].title(),
                "url": url
            })

    # Remove duplicates
    seen = set()
    unique_recommendations = []
    for rec in recommended:
        if rec["course_name"] not in seen:
            unique_recommendations.append(rec)
            seen.add(rec["course_name"])

    return unique_recommendations
