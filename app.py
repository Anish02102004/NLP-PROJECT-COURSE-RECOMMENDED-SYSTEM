import os
import pandas as pd
from flask import Flask, render_template, request, redirect, flash
from werkzeug.utils import secure_filename
import tempfile
from pathlib import Path

from src.extractor import extract_text_from_pdf, extract_skills
from src.recommender import load_courses, recommend_courses, load_role_skill_mapping

# Use temp directory for better compatibility - FIXED PERMISSIONS ISSUE
UPLOAD_FOLDER = os.path.join(tempfile.gettempdir(), "resume_parser", "data", "resumes")
ALLOWED_EXTENSIONS = {"pdf"}

app = Flask(__name__)
app.secret_key = "supersecretkey"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Ensure upload directory exists with proper permissions
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Synonyms mapping for better skill matching
SKILL_SYNONYMS = {
    "aws": ["amazon web services"],
    "ml": ["machine learning"],
    "ai": ["artificial intelligence"],
    "js": ["javascript"],
    "html5": ["html"],
    "css3": ["css"]
}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def normalize_skill(skill):
    return skill.lower().strip().replace("-", " ").replace("_", " ")

def skills_match(skill1, skill2):
    s1 = normalize_skill(skill1)
    s2 = normalize_skill(skill2)
    if s1 == s2:
        return True
    # Check synonyms both ways
    for key, syns in SKILL_SYNONYMS.items():
        if (s1 == key and s2 in syns) or (s2 == key and s1 in syns):
            return True
    return False

def find_missing_skills(required, extracted):
    missing = []
    for r_skill in required:
        if not any(skills_match(r_skill, e_skill) for e_skill in extracted):
            missing.append(r_skill)
    return missing

# Load datasets once at startup
try:
    courses_df = load_courses("data/courses.csv")
    role_df = load_role_skill_mapping()
except Exception as e:
    print(f"Error loading datasets: {e}")
    courses_df = pd.DataFrame()
    role_df = pd.DataFrame()

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        if "resume" not in request.files:
            flash("No file part")
            return redirect(request.url)

        file = request.files["resume"]
        role = request.form.get("role")

        if not role or role.strip() == "":
            flash("Please enter your desired role")
            return redirect(request.url)

        if file.filename == "":
            flash("No selected file")
            return redirect(request.url)

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            
            # Ensure directory exists
            os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
            
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            
            try:
                file.save(save_path)
                print(f"File successfully saved to: {save_path}")
            except PermissionError as e:
                flash(f"Permission denied: Cannot save file. Please check directory permissions.")
                print(f"Permission error: {e}")
                return redirect(request.url)
            except Exception as e:
                flash(f"Error saving file: {str(e)}")
                print(f"Error saving file: {e}")
                return redirect(request.url)

            # Extract skills from PDF
            try:
                text = extract_text_from_pdf(save_path)
                extracted_skills = extract_skills(text)
                print(f"Extracted skills: {extracted_skills}")
            except Exception as e:
                flash(f"Error processing PDF: {str(e)}")
                print(f"Error processing PDF: {e}")
                return redirect(request.url)

            # Find required skills for the role
            try:
                job_row = role_df[role_df["job_role"].str.lower() == role.lower()]
                if not job_row.empty:
                    required_skills = job_row.iloc[0]["required_skills"].split(",")
                    required_skills = [s.strip().lower() for s in required_skills]
                else:
                    required_skills = []
                    flash(f"Role '{role}' not found in database. Using extracted skills only.")
                
                print(f"Required skills for {role}: {required_skills}")
            except Exception as e:
                flash(f"Error finding role skills: {str(e)}")
                required_skills = []
                print(f"Error finding role skills: {e}")

            # Normalize extracted skills
            extracted_skills_norm = [normalize_skill(s) for s in extracted_skills]

            # Find missing skills with synonym matching
            missing_skills = find_missing_skills(required_skills, extracted_skills_norm)
            print(f"Missing skills: {missing_skills}")

            # Save extracted skills to CSV database
            try:
                db_path = "data/resume_database.csv"
                os.makedirs(os.path.dirname(db_path), exist_ok=True)
                
                if os.path.exists(db_path):
                    df_db = pd.read_csv(db_path)
                else:
                    df_db = pd.DataFrame(columns=["filename", "extracted_skills"])
                
                df_db = pd.concat(
                    [df_db, pd.DataFrame([{"filename": filename, "extracted_skills": ";".join(extracted_skills)}])],
                    ignore_index=True,
                )
                df_db.to_csv(db_path, index=False)
                print(f"Skills saved to database: {db_path}")
            except Exception as e:
                print(f"Warning: Could not save to database: {e}")
                # Continue without saving to database

            # Recommend courses for missing skills
            try:
                recommendations = recommend_courses(role, missing_skills, courses_df)
                print(f"Recommended courses: {len(recommendations)}")
            except Exception as e:
                flash(f"Error generating course recommendations: {str(e)}")
                recommendations = []
                print(f"Error generating recommendations: {e}")

            return render_template(
                "result.html",
                skills=extracted_skills,
                missing_skills=missing_skills,
                role=role,
                recommendations=recommendations,
            )
        else:
            flash("Allowed file type is PDF")
            return redirect(request.url)

    return render_template("index.html")

@app.errorhandler(500)
def internal_error(error):
    flash("An internal error occurred. Please try again.")
    return redirect(request.url)

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

if __name__ == "__main__":
    print(f"Upload folder: {app.config['UPLOAD_FOLDER']}")
    print(f"Temporary directory: {tempfile.gettempdir()}")
    app.run(debug=True)