import os
from flask import Flask, render_template, request, redirect, url_for, flash
from werkzeug.utils import secure_filename
import pandas as pd

from src.extractor import extract_text_from_pdf, extract_skills
from src.recommender import load_courses, recommend_courses

UPLOAD_FOLDER = "data/resumes"
ALLOWED_EXTENSIONS = {"pdf"}

app = Flask(__name__)
app.secret_key = "supersecretkey"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

courses_df = load_courses()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        # Check if file part present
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
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            file.save(save_path)

            # Extract text and skills
            text = extract_text_from_pdf(save_path)
            skills = extract_skills(text)

            # Save to resume_database.csv
            db_path = "data/resume_database.csv"
            df_db = pd.read_csv(db_path)
            new_row = {"filename": filename, "extracted_skills": ";".join(skills)}
            df_db = df_db.append(new_row, ignore_index=True)
            df_db.to_csv(db_path, index=False)

            # Recommend courses
            recommendations = recommend_courses(role, skills, courses_df)

            return render_template("result.html", skills=skills, role=role, recommendations=recommendations)

        else:
            flash("Allowed file type is pdf")
            return redirect(request.url)

    return render_template("index.html")
    
if __name__ == "__main__":
    app.run(debug=True)
