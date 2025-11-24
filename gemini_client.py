import os
import json
from dotenv import load_dotenv
from google import genai
import base64

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise ValueError("GEMINI_API_KEY not set in .env")

client = genai.Client(api_key=API_KEY)

# Use Gemini 2.0 Flash
MODEL_NAME = "gemini-2.0-flash"


def _clean_json_text(text: str) -> str:
    """
    Remove markdown fences and keep only the JSON object/array part.
    """
    text = text.strip()
    # Remove ```json ... ``` if present
    text = text.replace("```json", "").replace("```", "").strip()

    # Try to find first [ or { and slice from there
    start_arr = text.find("[")
    start_obj = text.find("{")

    if start_arr != -1 and (start_obj == -1 or start_arr < start_obj):
        return text[start_arr:]
    if start_obj != -1:
        return text[start_obj:]
    return text


def ask_gemini(prompt: str) -> str:
    """
    Simple helper if you want a normal chat-style reply somewhere else.
    Not used by app.py right now, but safe to keep.
    """
    resp = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )
    return (resp.text or "").strip()


def generate_interview_questions(company: str, role: str, round_type: str, difficulty: str):
    """
    Ask Gemini to generate EXACTLY 20 questions:
      - 5 Technical
      - 5 DSA
      - 5 Communication
      - 5 Logical Reasoning

    Return a Python list of dicts:
    [
      {"category": "Technical", "question": "..."},
      ...
    ]
    """

    prompt = f"""
You are an expert interviewer.

Generate EXACTLY 16 interview questions in STRICT JSON format.

Rules:
- Output ONLY JSON, no explanations, no markdown.
- Return a JSON array (list) of 20 objects.
- Each object must have:
    "category": one of ["Technical", "DSA", "Communication", "Logical Reasoning"]
    "question": the question text.
- There must be exactly 4 questions for each category.

Context:
- Company: {company}
- Role: {role}
- Round Type: {round_type}
- Difficulty: {difficulty}

Example of the JSON format (do NOT include comments):

[
  {{"category": "Technical", "question": "Explain the concept of OOP in Python."}},
  {{"category": "DSA", "question": "What is a binary search tree?"}}
]
"""

    resp = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    raw = (resp.text or "").strip()
    print("\n===== RAW GEMINI QUESTIONS OUTPUT =====")
    print(raw)
    print("=======================================\n")

    cleaned = _clean_json_text(raw)

    try:
        data = json.loads(cleaned)

        # Ensure it's a list of dicts
        if isinstance(data, dict):
            data = [data]

        # Limit to 20 just in case
        return data[:16]

    except Exception as e:
        print("❌ Error parsing question JSON from Gemini:", e)
        print("CLEANED TEXT:", cleaned)
        # Fallback: return empty list so app shows "Interview complete"
        return []


def evaluate_interview(company: str, role: str, questions, answers):
    """
    Ask Gemini to evaluate the interview and return:

    {
      "overall_score": 78,
      "category_scores": {
          "Technical": 80,
          "DSA": 75,
          "Communication": 70,
          "Logical Reasoning": 90
      },
      "feedback": {
          "Technical": "...",
          "DSA": "...",
          "Communication": "...",
          "Logical Reasoning": "...",
          "overall": "..."
      }
    }
    """

    # Pair questions & answers for Gemini
    qa_pairs = []
    for q, a in zip(questions, answers):
        qa_pairs.append({
            "category": q.get("category", ""),
            "question": q.get("question", ""),
            "answer": a
        })

    prompt = f"""
You are an interview evaluator.

Evaluate this candidate based on the following Q&A.
Return STRICT JSON ONLY in the exact format below.
No markdown, no extra text, only JSON.

Format to follow:

{{
  "overall_score": 82,
  "category_scores": {{
    "Technical": 80,
    "DSA": 75,
    "Communication": 70,
    "Logical Reasoning": 90
  }},
  "feedback": {{
    "Technical": "feedback for technical...",
    "DSA": "feedback for dsa...",
    "Communication": "feedback for communication...",
    "Logical Reasoning": "feedback for reasoning...",
    "overall": "overall summary..."
  }}
}}

Context:
- Company: {company}
- Role: {role}

Q&A data (JSON list):
{json.dumps(qa_pairs, ensure_ascii=False)}
"""

    resp = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    raw = (resp.text or "").strip()
    print("\n===== RAW GEMINI EVALUATION OUTPUT =====")
    print(raw)
    print("========================================\n")

    cleaned = _clean_json_text(raw)

    try:
        data = json.loads(cleaned)
        return data
    except Exception as e:
        print("❌ Error parsing evaluation JSON from Gemini:", e)
        print("CLEANED TEXT:", cleaned)
        # Safe fallback
        return {
            "overall_score": 0,
            "category_scores": {
                "Technical": 0,
                "DSA": 0,
                "Communication": 0,
                "Logical Reasoning": 0
            },
            "feedback": {
                "Technical": "",
                "DSA": "",
                "Communication": "",
                "Logical Reasoning": "",
                "overall": "Evaluation failed due to parsing error."
            }
        }
def generate_mcqs(company: str, role: str, round_type: str, difficulty: str, num_questions: int = 15):
    """
    Generate EXACTLY num_questions MCQs using Gemini 2.0 Flash.

    Return format:
    [
      {
        "category": "Technical",
        "question": "...",
        "options": ["Option 1", "Option 2", "Option 3", "Option 4"],
        "correct_option": "A"
      },
      ...
    ]
    """
    prompt = f"""
You are an expert interviewer.

Generate EXACTLY {num_questions} multiple-choice questions (MCQs)
for an interview.

Context:
- Company: {company}
- Role: {role}
- Round type: {round_type}
- Difficulty: {difficulty}

Rules:
- Output ONLY JSON. No explanations, no markdown, no extra text.
- Return a JSON array of {num_questions} objects.
- Each object must have:
    "category": one of ["Technical", "DSA", "Communication", "Logical Reasoning"]
    "question": the question text (string)
    "options": array of exactly 4 answer choices (strings)
    "correct_option": one of "A", "B", "C", or "D"
- Make questions relevant to the role and difficulty.

Example JSON format (do NOT include this as text, just follow the format):

[
  {{
    "category": "Technical",
    "question": "What is polymorphism in OOP?",
    "options": [
      "It allows objects to take many forms",
      "It hides internal details",
      "It binds data and methods",
      "It is a type of inheritance"
    ],
    "correct_option": "A"
  }}
]
    """

    resp = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    raw = (resp.text or "").strip()
    print("\n===== RAW GEMINI MCQ OUTPUT =====")
    print(raw)
    print("=================================\n")

    cleaned = _clean_json_text(raw)

    try:
        data = json.loads(cleaned)
        if isinstance(data, dict):
            data = [data]
        return data[:num_questions]
    except Exception as e:
        print("❌ Error parsing MCQ JSON from Gemini:", e)
        print("CLEANED TEXT:", cleaned)
        return []


client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def text_to_speech(text):
    response = client.models.generate_content(
        model="gemini-2.0-flash-tts",
        contents=text
    )
    audio_base64 = response.audio.data
    return audio_base64
