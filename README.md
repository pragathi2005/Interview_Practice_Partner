# 🚀 Interview Practice Partner

An AI-powered platform to prepare for interviews using **Chat Mode**, **Voice Mode**, and **MCQ Mode**.

---

## ⭐ Overview

**Interview Practice Partner** is a smart and interactive web application designed to simulate real interview environments. It uses **Google Gemini 2.0 Flash** and **Groq Llama 3.3 (70B)** models to generate personalized interview questions and evaluate user answers.

Users can choose from:
✔ Manual input-based interview
✔ Document upload-based interview
✔ Chat interview
✔ Voice interview
✔ MCQ test

The platform helps users improve **technical**, **DSA**, **communication**, and **logical reasoning** skills.

---

## 🧠 Features

### 🔹 **1. Manual Input Interview**

Users enter:

* Company
* Job role
* Interview round
* Difficulty level
  AI generates customized questions based on inputs.

---

### 🔹 **2. Document Upload Interview**

Users upload:

* Resume
* Job description
* Any text/Doc/PDF

The backend extracts:

* Company
* Role

Then generates interview questions accordingly.

---

### 🔹 **3. Chat Interview**

* 20 dynamically generated questions
* Covers Technical, DSA, Communication, Logical Reasoning
* AI evaluates answers
* Final results include:

  * Overall score
  * Category-wise scores
  * Detailed feedback

---

### 🔹 **4. Voice Interview**

* AI asks questions using **female text-to-speech**
* User answers via microphone
* Speech converted to text
* AI evaluates clarity, correctness & communication
* Returns structured JSON feedback

---

### 🔹 **5. MCQ Test**

* 15 MCQs generated using AI
* Auto scoring
* Displays correct answers vs user answers

---

## 🛠️ Tech Stack

### **Frontend**

* HTML
* CSS (Purple Glossy Theme)
* JavaScript

### **Backend**

* Python
* Flask
* Flask-Session
* MySQL (optional for storing user inputs)

### **AI Models**

* **Google Gemini 2.0 Flash** (Questions, MCQs, Evaluation)
* **Groq Llama 3.3 70B** (Voice Answer Evaluation)

---

## 📁 Project Structure

```
Interview_Practice_Partner/
│
├── app.py                 # Main backend Flask app
├── gemini_client.py       # Handles Gemini API calls
├── database.py            # DB connection (MySQL)
│
├── static/
│   └── css/
│       └── style.css      # Purple glossy theme
│
├── templates/
│   ├── index.html
│   ├── learning_options.html
│   ├── chat.html
│   ├── voice_interview.html
│   ├── mcq_test.html
│   ├── mcq_result.html
│   └── result.html
│
├── uploads/               # Uploaded documents (resume/JD)
└── requirements.txt       # Dependencies
```

---

## ⚙️ Installation & Setup

### **1. Clone the repository**

```bash
git clone https://github.com/pragathi2005/Interview_Practice_Partner.git
cd Interview_Practice_Partner
```

### **2. Create and activate virtual environment**

```bash
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
.venv\Scripts\activate     # Windows
```

### **3. Install dependencies**

```bash
pip install -r requirements.txt
```

### **4. Add API Keys**

Create a `.env` file:

```
GEMINI_API_KEY=your_gemini_key
GROQ_API_KEY=your_groq_key
```

### **5. Run the app**

```bash
python app.py
```

App runs at:

```
http://127.0.0.1:5000
```

---

## 🧪 Usage

### ✔ Start the app → Select input method

### ✔ Choose Chat / Voice / MCQ

### ✔ Complete interview

### ✔ View results + feedback

---

## 🌐 Deployment

You can deploy this on:

* **Render**
* **Railway**
* **AWS EC2**
* **Heroku**
* *(Not Vercel – Flask backend must run on a server)*

I can help you deploy if you want.

---

## 🤝 Contributing

Pull requests are welcome!
For major changes, open an issue first to discuss what you'd like to modify.

---

## 📜 License

This project is licensed under the **MIT License**.

---

## 👩‍💻 Author

**Pragathi Reddy**
