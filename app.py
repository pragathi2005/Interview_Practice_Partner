

from flask import Flask, render_template, request, redirect, url_for, jsonify, session
from werkzeug.utils import secure_filename
import os
from database import get_db_connection
from gemini_client import generate_interview_questions, evaluate_interview, generate_mcqs

from groq import Groq
import os
from flask_session import Session


groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))


app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

app.config["SESSION_TYPE"] = "filesystem"
app.config["SESSION_FILE_DIR"] = "./flask_session/"
app.config["SESSION_PERMANENT"] = False
Session(app)

# Needed for session
app.secret_key = "super-secret-key-change-this"  # for demo; in real app keep it secure


# ---------------- HOME PAGE ----------------
@app.route("/")
def index():
    return render_template("index.html")


# ---------------- MANUAL INPUT ----------------
@app.route("/submit-manual", methods=["POST"])
def submit_manual():
    company = request.form.get("company")
    role = request.form.get("role")
    round_type = request.form.get("round")
    difficulty = request.form.get("difficulty")

    # Save to DB
    conn = get_db_connection()
    cursor = conn.cursor()

    query = """
        INSERT INTO user_inputs (company, role, round_type, difficulty)
        VALUES (%s, %s, %s, %s)
    """
    cursor.execute(query, (company, role, round_type, difficulty))
    conn.commit()
    cursor.close()
    conn.close()

    # Save to session for interview context
    session["company"] = company
    session["role"] = role
    session["round_type"] = round_type
    session["difficulty"] = difficulty

    # Clear any previous interview state
    session.pop("interview_questions", None)
    session.pop("interview_answers", None)
    session.pop("current_index", None)
    session.pop("evaluation", None)

    return redirect(url_for("learning_options"))


# ---------------- FILE UPLOAD ----------------
@app.route("/upload-doc", methods=["POST"])
def upload_doc():
    file = request.files["docfile"]

    if file:
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        file.save(file_path)

        conn = get_db_connection()
        cursor = conn.cursor()

        query = "INSERT INTO user_inputs (document_path) VALUES (%s)"
        cursor.execute(query, (file_path,))
        conn.commit()
        cursor.close()
        conn.close()

        # For now, company/role from doc upload are unknown; you could parse later
        session["company"] = "Unknown Company"
        session["role"] = "Unknown Role"
        session["round_type"] = "General"
        session["difficulty"] = "medium"

        session.pop("interview_questions", None)
        session.pop("interview_answers", None)
        session.pop("current_index", None)
        session.pop("evaluation", None)

    return redirect(url_for("learning_options"))


# ---------------- LEARNING OPTIONS ----------------
@app.route("/learn")
def learning_options():
    return render_template("learning_options.html")


# ---------------- VOICE PLACEHOLDER ----------------
@app.route("/voice_interview")
def voice_interview():
    return render_template("voice_interview.html")


# Save voice interview answers
@app.route("/voice_feedback_local", methods=["POST"])
def voice_feedback_local():
    data = request.get_json()
    session["voice_answers"] = data.get("answers", [])
    print("User Voice Answers:", session["voice_answers"])
    return {"ok": True}

@app.route("/voice_ai_feedback", methods=["POST"])
def voice_ai_feedback():
    answers = session.get("voice_answers", [])

    if not answers:
        return {"error": "No answers stored"}, 400

    prompt = f"""
You are a senior technical interviewer.
Evaluate this candidate based on their spoken interview answers.

ANSWERS:
{answers}

Give friendly, structured feedback.

Return JSON only:
{{
  "overall_score": number between 1-100,
  "technical_feedback": "...",
  "dsa_feedback": "...",
  "communication_feedback": "...",
  "logical_feedback": "...",
  "summary": "5-6 line detailed friendly feedback"
}}
"""

    try:
        result = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}]
        )
        output = result.choices[0].message.content
    except Exception as e:
        return {"error": str(e)}, 500

    # Clean triple ticks if model included
    import re, json
    clean = re.sub(r"```(?:json)?|```", "", output).strip()

    try:
        feedback = json.loads(clean)
    except:
        # Try extracting { ... }
        m = re.search(r"\{.*\}", clean, re.S)
        if not m:
            return {"error": "Invalid JSON returned by model"}, 500
        feedback = json.loads(m.group(0))

    return {"feedback": feedback}


# ---------------- MCQ PLACEHOLDER ----------------
@app.route("/mcq")
def mcq_test():
    company = session.get("company", "Some Company")
    role = session.get("role", "Some Role")
    round_type = session.get("round_type", "TR")
    difficulty = session.get("difficulty", "medium")

    # Generate 15 MCQs using Gemini
    mcqs = generate_mcqs(company, role, round_type, difficulty, num_questions=15)

    # Save to session so we can evaluate later
    session["mcqs"] = mcqs

    return render_template("mcq_test.html", mcqs=mcqs)

@app.route("/submit-mcq", methods=["POST"])
def submit_mcq():
    mcqs = session.get("mcqs", [])
    user_answers = []
    correct_count = 0

    for idx, q in enumerate(mcqs):
        ans = request.form.get(f"q{idx}")  # "A" / "B" / "C" / "D" or None
        user_answers.append(ans)
        if ans and ans == q.get("correct_option"):
            correct_count += 1

    total = len(mcqs)
    score = int(correct_count * 100 / total) if total else 0

    # You can also store detailed breakdown if you want later
    return render_template(
        "mcq_result.html",
        score=score,
        correct_count=correct_count,
        total=total,
        mcqs=mcqs,
        user_answers=user_answers
    )



# ---------------- CHAT INTERVIEW (20 Questions) ----------------
@app.route("/chat")
def chat_interview():
    # Just render the chat UI; questions will be handled via /chat_next
    return render_template("chat.html")


@app.route("/chat_next", methods=["POST"])
def chat_next():
    data = request.get_json() or {}
    user_answer = data.get("answer")

    questions = session.get("interview_questions")
    answers = session.get("interview_answers", [])
    current_index = session.get("current_index", 0)

    company = session.get("company", "Some Company")
    role = session.get("role", "Some Role")
    round_type = session.get("round_type", "TR")
    difficulty = session.get("difficulty", "medium")

    # FIRST TIME → generate questions
    if questions is None:
        questions = generate_interview_questions(company, role, round_type, difficulty)
        session["interview_questions"] = questions
        answers = []
        session["interview_answers"] = answers
        session["current_index"] = 0
        return jsonify({
            "done": False,
            "question_number": 1,
            "total_questions": len(questions),
            "category": questions[0]["category"],
            "question": questions[0]["question"],
        })

    # SAVE ANSWER ONLY IF USER REALLY ANSWERED
    if user_answer and user_answer.strip() != "":
        answers.append(user_answer)
        session["interview_answers"] = answers

    # CHECK END OF INTERVIEW
    if len(answers) >= len(questions):
        evaluation = evaluate_interview(company, role, questions, answers)
        session["evaluation"] = evaluation
        return jsonify({"done": True, "message": "Interview complete. Redirecting to results..."})

    # SEND NEXT QUESTION
    q = questions[len(answers)]
    session["current_index"] = len(answers)

    return jsonify({
        "done": False,
        "question_number": len(answers) + 1,
        "total_questions": len(questions),
        "category": q["category"],
        "question": q["question"],
    })


# ---------------- RESULTS PAGE ----------------
@app.route("/results")
def results():
    evaluation = session.get("evaluation")
    if not evaluation:
        return "No evaluation available. Please complete an interview first."

    overall_score = evaluation.get("overall_score", 0)
    category_scores = evaluation.get("category_scores", {})
    feedback = evaluation.get("feedback", {})

    # Ensure all 4 categories exist
    for cat in ["Technical", "DSA", "Communication", "Logical Reasoning"]:
        category_scores.setdefault(cat, 0)
        feedback.setdefault(cat, "")

    return render_template(
        "result.html",
        overall_score=overall_score,
        category_scores=category_scores,
        feedback=feedback
    )


# ---------------- RUN APP ----------------
if __name__ == "__main__":
    app.run(debug=True)
