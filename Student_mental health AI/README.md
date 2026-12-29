MindGuard – Student Mental Health AI

Project objective

MindGuard is a Flask-based BCA academic project for monitoring student emotional wellbeing through text, speech, behavior and multimodal analysis. It combines machine-learning/heuristic analysis with wellness scoring, recommendations, alerts, reports and a supportive AI Counselor.

Important: MindGuard is a wellness-support and academic project. It is not a medical diagnostic system and the AI Counselor is not a doctor or licensed therapist.

Features

Student registration, login and logout

Role-based student/admin/teacher access

Student dashboard and profile

Text emotion analysis

Speech emotion analysis

Behavior analysis

Multimodal emotion fusion

Risk-level assessment

Wellness score

Recommendations

AI Counselor with supportive local responses

MySQL-backed counselor chat history

Clear-chat function with student-level data isolation

Prediction history

Reports and PDF report download

Admin/teacher student management

Alerts and mark-as-read

Charts and responsive MindGuard UI

Light/dark theme

Technology stack

Python 3.10+ (the supplied development environment uses Python 3.12)

Flask

Flask-Login

MySQL 8

mysql-connector-python

HTML5, CSS3, JavaScript

Bootstrap 5

scikit-learn

NLTK

NumPy / Pandas

librosa / SoundFile

ReportLab

python-dotenv

System requirements

Windows 10/11 or another supported desktop OS

Python 3.10 or newer

MySQL Server 8.x

MySQL client or MySQL Workbench

A modern browser

Microphone access for speech analysis

Installation

1. Open the project

cd "C:\path\to\Student_mental health AI"

2. Create and activate a virtual environment

python -m venv venv
.\venv\Scripts\activate

If a working virtual environment is already present, it can be reused.

3. Install packages

python -m pip install --upgrade pip
pip install -r requirements.txt

4. Configure MySQL

Create the database:

CREATE DATABASE student_mental_health_ai
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

The application uses database/schema.sql to create the required tables safely when it starts.

5. Configure environment variables

Copy .env.example to .env and set the real MySQL password and a strong secret key.

Example:

DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=student_mental_health_ai
SECRET_KEY=your_long_random_secret
ADMIN_EMAIL=admin@mindguard.edu
ADMIN_PASSWORD=your_strong_admin_password

Never commit .env.

If ADMIN_PASSWORD is not set, the application will not create a new default administrator automatically. An existing administrator is left unchanged.

Database structure

The main MySQL tables are:

users

students

predictions

alerts

chat_history

The counselor uses the following chat_history columns:

id

student_id

user_message

ai_response

created_at

No sender column is required.

The application does not intentionally drop tables or delete all existing project data.

The supplied mental_health.db file is a legacy SQLite artifact. The current application uses MySQL through utils/db_manager.py; it does not use this SQLite file for application data.

Run the project

python -m py_compile app.py
python -m py_compile config.py
python -m py_compile utils\db_manager.py
python app.py

Open:

http://127.0.0.1:5000

Main modules

app.py
    Flask routes, authentication, dashboards, analysis APIs,
    counselor, reports and alerts.

config.py
    Environment-based application and MySQL configuration.

utils/db_manager.py
    MySQL connection, schema initialization and CRUD operations.

utils/text_analyzer.py
    Text emotion analysis.

utils/speech_analyzer.py
    Audio/speech analysis.

utils/behavior_analyzer.py
    Student behavior/wellness indicators.

utils/prediction_engine.py
    Analysis integration and multimodal fusion.

utils/wellness_score.py
    Wellness score calculation.

utils/recommendation_engine.py
    Recommendations.

utils/ai_counselor.py
    Supportive rule-based counselor with safety checks.

utils/report_generator.py
    PDF report generation.

templates/
    Flask/Jinja pages.

static/css/
    MindGuard styling.

static/js/
    Shared sidebar, theme, chart and progress functionality.

AI/ML functionality

The current implementation uses the project's existing analyzers and prediction engine. The multimodal flow can combine available text, speech and behavior results into a final emotion/risk result.

Model accuracy should only be reported from measured experiments; this project does not fabricate accuracy values.

AI Counselor

The counselor is intentionally local and does not require an external generative-AI API. It:

Checks the student's authenticated session.

Loads the student's latest prediction and profile indicators.

Calculates the current wellness score.

Generates a supportive response using the existing AICounselor.

Saves the complete user/AI exchange to MySQL.

Returns JSON for the web interface.

High-risk/self-harm language receives safety-focused guidance encouraging immediate contact with trusted people, qualified professionals or emergency services when appropriate.

Testing

Python syntax

python -m py_compile app.py
python -m py_compile config.py
python -m py_compile models\user.py
python -m py_compile models\student.py
python -m py_compile models\prediction.py
python -m py_compile models\alert.py
python -m py_compile utils\db_manager.py
python -m py_compile utils\ai_counselor.py
python -m py_compile utils\prediction_engine.py

Counselor database checks

SELECT *
FROM chat_history
ORDER BY created_at ASC;

SELECT *
FROM chat_history
WHERE student_id = 1
ORDER BY created_at ASC;

Manual flow

Register or log in as a student.

Open Dashboard.

Run an available analysis.

Open AI Counselor.

Send a message.

Confirm the AI response appears.

Refresh the counselor page.

Confirm history remains.

Send another message.

Clear chat.

Confirm only that student's counselor history is removed.

Log out and verify protected pages require login.

Screenshots

Add final screenshots of:

Login

Dashboard

Text analysis

Speech analysis

Behavior analysis

Multimodal analysis

AI Counselor

Reports

Alerts

Student profile

Known limitations

The AI Counselor is a supportive rule-based assistant, not a clinical diagnostic system.

Speech analysis depends on the available audio-processing libraries and browser microphone support.

MySQL must be running and correctly configured.

The supplied project does not include a separately trained model artifact directory; the existing analysis implementation is used as provided.

External emergency/crisis information is intentionally kept general so the application does not present itself as a clinical service.

Future enhancements

Add a separately validated trained model pipeline with versioned model artifacts.

Add stronger multilingual NLP support.

Add secure CSRF protection for state-changing browser requests.

Add automated unit/integration tests.

Add institution-configured counselor and emergency-resource information.

Add privacy/consent controls and audit logging for production deployment.

Deploy behind HTTPS with production-grade secret management.

Project structure

Student_mental health AI/
├── app.py
├── config.py
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
├── database/
│   └── schema.sql
├── models/
├── utils/
├── templates/
└── static/
    ├── css/
    ├── js/
    ├── images/
    ├── reports/
    └── uploads/