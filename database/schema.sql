-- Student Mental Health AI - Database Schema
-- MySQL 8 Schema

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(150) UNIQUE NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) DEFAULT 'student',
    full_name VARCHAR(150),
    department VARCHAR(100),
    year INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    age INT,
    gender VARCHAR(30),
    semester INT,
    attendance DOUBLE DEFAULT 0.0,
    cgpa DOUBLE DEFAULT 0.0,
    stress_level INT DEFAULT 0,
    sleep_hours DOUBLE DEFAULT 0.0,
    social_activity INT DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    prediction_type VARCHAR(30) NOT NULL,
    text_emotion VARCHAR(30),
    speech_emotion VARCHAR(30),
    behavior_emotion VARCHAR(30),
    final_emotion VARCHAR(30) NOT NULL,
    risk_level VARCHAR(30) NOT NULL,
    confidence_score DOUBLE NOT NULL,
    input_text TEXT,
    recommendations TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS alerts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    message TEXT NOT NULL,
    severity VARCHAR(20) NOT NULL,
    status VARCHAR(20) DEFAULT 'unread',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- NOTE: MySQL does not support "CREATE INDEX IF NOT EXISTS".
-- DBManager._init_db() executes these and silently ignores
-- "duplicate key name" errors (MySQL error 1061) so this file
-- can be safely re-run every time the app starts.
CREATE INDEX idx_predictions_student ON predictions(student_id);
CREATE INDEX idx_alerts_student ON alerts(student_id);
CREATE INDEX idx_alerts_status ON alerts(status);

-- =============================================================================
-- AI COUNSELOR CHAT HISTORY
-- =============================================================================

CREATE TABLE IF NOT EXISTS chat_history (
    id INT AUTO_INCREMENT PRIMARY KEY,

    student_id INT NOT NULL,

    user_message TEXT NOT NULL,

    ai_response TEXT NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (student_id)
        REFERENCES students(id)
        ON DELETE CASCADE

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX idx_chat_history_student
    ON chat_history(student_id);

CREATE INDEX idx_chat_history_created
    ON chat_history(created_at);