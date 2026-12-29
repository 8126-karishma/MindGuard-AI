"""
Database Manager - handles all MySQL operations
for Student Mental Health AI
"""

import os

import mysql.connector
from mysql.connector import Error as MySQLError

from datetime import datetime, timedelta

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from config import Config

from models.user import User
from models.student import Student
from models.prediction import Prediction
from models.alert import Alert


class DBManager:
    """Handles all MySQL database operations."""

    ER_DUP_KEYNAME = 1061
    # ==================================================================
    # INITIALIZATION
    # ==================================================================

    def __init__(
        self,
        host=None,
        user=None,
        password=None,
        database=None,
        port=None
    ):
        self.host = host or Config.DB_HOST
        self.user = user or Config.DB_USER
        self.password = (
            password
            if password is not None
            else Config.DB_PASSWORD
        )
        self.database = database or Config.DB_NAME
        self.port = port or Config.DB_PORT

        self._init_db()
        self._init_otp_columns()
        self._seed_admin()

    # ==================================================================
    # CONNECTION
    # ==================================================================

    def _get_conn(self):
        """Create and return a MySQL connection."""

        return mysql.connector.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            database=self.database
        )

    def _execute(
        self,
        query,
        params=None,
        fetch=None,
        commit=False
    ):
        """
        Execute one SQL query.

        fetch:
            None
            'one'
            'all'

        commit:
            True for INSERT / UPDATE / DELETE.
        """

        conn = None
        cursor = None

        try:
            conn = self._get_conn()

            cursor = conn.cursor(
                dictionary=True
            )

            cursor.execute(
                query,
                params or ()
            )

            result = None

            if fetch == "one":
                result = cursor.fetchone()

            elif fetch == "all":
                result = cursor.fetchall()

            if commit:
                conn.commit()
                result = cursor.lastrowid

            return result

        finally:

            if cursor:
                cursor.close()

            if conn:
                conn.close()

    # ==================================================================
    # DATABASE INITIALIZATION
    # ==================================================================

    def _init_db(self):
        """Create database tables from schema.sql."""

        schema_path = os.path.join(
            os.path.dirname(
                os.path.dirname(__file__)
            ),
            "database",
            "schema.sql"
        )

        if not os.path.exists(schema_path):
            raise FileNotFoundError(
                f"schema.sql not found: {schema_path}"
            )

        conn = self._get_conn()
        cursor = conn.cursor()

        try:

            with open(
                schema_path,
                "r",
                encoding="utf-8"
            ) as file:

                sql = file.read()

            statements = [
                statement.strip()
                for statement in sql.split(";")
                if statement.strip()
            ]

            for statement in statements:

                try:
                    cursor.execute(statement)

                except mysql.connector.Error as e:

                    # Ignore duplicate index errors.
                    if e.errno != self.ER_DUP_KEYNAME:
                        raise

            conn.commit()

        finally:

            cursor.close()
            conn.close()

    # ==================================================================
    # ADMIN SEED
    # ==================================================================

    def _seed_admin(self):
        """Create default admin if it does not exist."""

        admin_email = os.environ.get(
            "ADMIN_EMAIL",
            "admin@mindguard.edu"
        )

        admin_password = os.environ.get("ADMIN_PASSWORD")

        existing_admin = self.get_user_by_email(
            admin_email
        )

        if existing_admin is None and not admin_password:
            print(
                "[DB] ADMIN_PASSWORD is not configured; "
                "skipping automatic admin creation."
            )
            return

        if existing_admin is None:

            self.create_user(
                username="admin",
                email=admin_email,
                password=admin_password,
                role="admin",
                full_name="System Administrator",
                phone=None,
                email_verified=True
            )

    # ==================================================================
    # USER OPERATIONS
    # ==================================================================

    def create_user(
        self,
        username,
        email,
        password,
        role="student",
        full_name=None,
        department=None,
        year=None,
        phone=None,
        email_verified=False
    ):
        """
        Create a user.

        Password is automatically hashed.

        Students automatically receive
        a linked students record.
        """

        password_hash = generate_password_hash(
            password
        )

        conn = None
        cursor = None

        try:

            conn = self._get_conn()
            cursor = conn.cursor()

            cursor.execute(
                """
                INSERT INTO users
                (
                    username,
                    email,
                    password_hash,
                    role,
                    full_name,
                    department,
                    year,
                    phone,
                    email_verified
                )
                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s
                )
                """,
                (
                    username,
                    email,
                    password_hash,
                    role,
                    full_name,
                    department,
                    year,
                    phone,
                    int(email_verified)
                )
            )

            user_id = cursor.lastrowid

            if role == "student":

                cursor.execute(
                    """
                    INSERT INTO students
                    (
                        user_id
                    )
                    VALUES
                    (
                        %s
                    )
                    """,
                    (user_id,)
                )

            conn.commit()

            return user_id

        except mysql.connector.IntegrityError:

            if conn:
                conn.rollback()

            return None

        except mysql.connector.Error as e:

            if conn:
                conn.rollback()

            print(
                f"Create user error: {e}"
            )

            return None

        finally:

            if cursor:
                cursor.close()

            if conn:
                conn.close()

    def get_user_by_id(self, user_id):
        """Get user by primary key."""

        row = self._execute(
            """
            SELECT *
            FROM users
            WHERE id = %s
            """,
            (user_id,),
            fetch="one"
        )

        return self._row_to_user(row)

    def get_user_by_email(self, email):
        """Get user by email."""

        row = self._execute(
            """
            SELECT *
            FROM users
            WHERE email = %s
            """,
            (email,),
            fetch="one"
        )

        return self._row_to_user(row)

    def get_user_by_username(self, username):
        """Get user by username."""

        row = self._execute(
            """
            SELECT *
            FROM users
            WHERE username = %s
            """,
            (username,),
            fetch="one"
        )

        return self._row_to_user(row)

    def user_exists(self, user_id):

        row = self._execute(
            """
            SELECT id
            FROM users
            WHERE id = %s
            """,
            (user_id,),
            fetch="one"
        )

        return row is not None

    def update_user(
        self,
        user_id,
        **kwargs
    ):
        """Update editable user fields."""

        allowed_fields = [
            "full_name",
            "department",
            "year",
            "email",
            "username",
            "phone"
        ]

        updates = {}

        for key, value in kwargs.items():

            if key not in allowed_fields:
                continue

            if value is None:
                continue

            if value == "":
                continue

            updates[key] = value

        if not updates:
            return False

        if "year" in updates:

            try:
                updates["year"] = int(
                    updates["year"]
                )

            except (
                TypeError,
                ValueError
            ):
                del updates["year"]

        if not updates:
            return False

        set_clause = ", ".join(
            f"{field} = %s"
            for field in updates
        )

        values = list(
            updates.values()
        )

        values.append(user_id)

        self._execute(
            f"""
            UPDATE users
            SET {set_clause}
            WHERE id = %s
            """,
            values,
            commit=True
        )

        return True

    def _row_to_user(self, row):

        if not row:
            return None

        user = User(
            id=row["id"],
            username=row["username"],
            email=row["email"],
            password_hash=row["password_hash"],
            role=row["role"],
            full_name=row.get("full_name"),
            department=row.get("department"),
            year=row.get("year"),
            created_at=row.get("created_at")
        )

        user.phone = row.get("phone")
        user.email_verified = bool(row.get("email_verified", 0))
        user.otp_hash = row.get("otp_hash")
        user.otp_expires_at = row.get("otp_expires_at")
        user.otp_purpose = row.get("otp_purpose")
        user.otp_method = row.get("otp_method")
        user.otp_last_sent_at = row.get("otp_last_sent_at")
        user.otp_attempts = row.get("otp_attempts", 0)

        return user


    # ==================================================================
    # OTP DATABASE INITIALIZATION
    # ==================================================================

    def _init_otp_columns(self):
        """Add OTP columns if they are missing from users."""

        required_columns = {
            "phone": """
                ALTER TABLE users
                ADD COLUMN phone VARCHAR(20) NULL
            """,
            "email_verified": """
                ALTER TABLE users
                ADD COLUMN email_verified
                TINYINT(1) NOT NULL DEFAULT 0
            """,
            "otp_hash": """
                ALTER TABLE users
                ADD COLUMN otp_hash VARCHAR(255) NULL
            """,
            "otp_expires_at": """
                ALTER TABLE users
                ADD COLUMN otp_expires_at DATETIME NULL
            """,
            "otp_purpose": """
                ALTER TABLE users
                ADD COLUMN otp_purpose VARCHAR(30) NULL
            """,
            "otp_method": """
                ALTER TABLE users
                ADD COLUMN otp_method VARCHAR(10) NULL
            """,
            "otp_last_sent_at": """
                ALTER TABLE users
                ADD COLUMN otp_last_sent_at DATETIME NULL
            """,
            "otp_attempts": """
                ALTER TABLE users
                ADD COLUMN otp_attempts INT NOT NULL DEFAULT 0
            """
        }

        conn = None
        cursor = None

        try:
            conn = self._get_conn()
            cursor = conn.cursor(dictionary=True)

            for column_name, alter_sql in required_columns.items():

                cursor.execute(
                    """
                    SELECT COUNT(*) AS total
                    FROM INFORMATION_SCHEMA.COLUMNS
                    WHERE TABLE_SCHEMA = %s
                    AND TABLE_NAME = 'users'
                    AND COLUMN_NAME = %s
                    """,
                    (self.database, column_name)
                )

                row = cursor.fetchone()

                if not row or row["total"] == 0:
                    try:
                        cursor.execute(alter_sql)
                        print(f"[DB] Added OTP column: {column_name}")
                    except mysql.connector.Error as e:
                        print(
                            f"[DB] Could not add {column_name}: {e}"
                        )

            conn.commit()

        except Exception as e:
            print(f"[DB] OTP initialization error: {e}")

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    # ==================================================================
    # OTP OPERATIONS
    # ==================================================================

    def get_user_verification(self, user_id):
        """Return OTP and verification information for a user."""

        return self._execute(
            """
            SELECT
                id,
                email,
                phone,
                email_verified,
                otp_hash,
                otp_expires_at,
                otp_purpose,
                otp_method,
                otp_last_sent_at,
                otp_attempts
            FROM users
            WHERE id = %s
            """,
            (user_id,),
            fetch="one"
        )

    def get_user_by_phone(self, phone):
        """Get a user by mobile number."""

        row = self._execute(
            """
            SELECT *
            FROM users
            WHERE phone = %s
            LIMIT 1
            """,
            (phone,),
            fetch="one"
        )

        return self._row_to_user(row)

    def get_phone_by_user_id(self, user_id):
        """Return a user's mobile number."""

        row = self._execute(
            """
            SELECT phone
            FROM users
            WHERE id = %s
            """,
            (user_id,),
            fetch="one"
        )

        return row.get("phone") if row else None

    def update_user_phone(self, user_id, phone):
        """Update a user's mobile number."""

        return self.update_user(
            user_id,
            phone=phone
        )

    def set_otp(
        self,
        user_id,
        otp,
        purpose,
        method,
        expiry_minutes=5
    ):
        """Hash and store an OTP."""

        otp_hash = generate_password_hash(otp)

        expires_at = (
            datetime.now()
            + timedelta(minutes=expiry_minutes)
        )

        try:
            self._execute(
                """
                UPDATE users
                SET
                    otp_hash = %s,
                    otp_expires_at = %s,
                    otp_purpose = %s,
                    otp_method = %s,
                    otp_last_sent_at = %s,
                    otp_attempts = 0
                WHERE id = %s
                """,
                (
                    otp_hash,
                    expires_at,
                    purpose,
                    method,
                    datetime.now(),
                    user_id
                ),
                commit=True
            )
            return True

        except Exception as e:
            print(f"[OTP] Set OTP error: {e}")
            return False

    def clear_otp(self, user_id):
        """Invalidate any currently stored OTP."""

        try:
            self._execute(
                """
                UPDATE users
                SET
                    otp_hash = NULL,
                    otp_expires_at = NULL,
                    otp_purpose = NULL,
                    otp_method = NULL,
                    otp_last_sent_at = NULL,
                    otp_attempts = 0
                WHERE id = %s
                """,
                (user_id,),
                commit=True
            )
            return True

        except Exception as e:
            print(f"[OTP] Clear OTP error: {e}")
            return False

    def verify_otp(
        self,
        user_id,
        otp,
        max_attempts=5
    ):
        """Verify an OTP and mark the account verified."""

        row = self._execute(
            """
            SELECT
                otp_hash,
                otp_expires_at,
                otp_attempts
            FROM users
            WHERE id = %s
            """,
            (user_id,),
            fetch="one"
        )

        if not row:
            return False, "OTP information not found."

        otp_hash = row.get("otp_hash")
        expires_at = row.get("otp_expires_at")
        attempts = int(row.get("otp_attempts", 0))

        if not otp_hash:
            return (
                False,
                "OTP not found. Please request a new OTP."
            )

        if attempts >= max_attempts:
            return (
                False,
                "Maximum OTP attempts exceeded. "
                "Please request a new OTP."
            )

        if not expires_at or datetime.now() > expires_at:
            return (
                False,
                "OTP has expired. Please request a new OTP."
            )

        if not check_password_hash(otp_hash, otp):

            attempts += 1

            self._execute(
                """
                UPDATE users
                SET otp_attempts = %s
                WHERE id = %s
                """,
                (attempts, user_id),
                commit=True
            )

            remaining = max_attempts - attempts

            if remaining <= 0:
                return (
                    False,
                    "Maximum OTP attempts exceeded. "
                    "Please request a new OTP."
                )

            return (
                False,
                f"Invalid OTP. {remaining} attempts remaining."
            )

        self._execute(
            """
            UPDATE users
            SET
                email_verified = 1,
                otp_hash = NULL,
                otp_expires_at = NULL,
                otp_purpose = NULL,
                otp_method = NULL,
                otp_last_sent_at = NULL,
                otp_attempts = 0
            WHERE id = %s
            """,
            (user_id,),
            commit=True
        )

        return True, "OTP verified successfully."

    def is_email_verified(self, user_id):
        """Check whether the user's OTP verification is complete."""

        row = self._execute(
            """
            SELECT email_verified
            FROM users
            WHERE id = %s
            """,
            (user_id,),
            fetch="one"
        )

        return bool(row.get("email_verified", 0)) if row else False

    # ==================================================================
    # STUDENT OPERATIONS
    # ==================================================================

    def get_student_by_user_id(
        self,
        user_id
    ):
        """Get student profile using user ID."""

        row = self._execute(
            """
            SELECT *
            FROM students
            WHERE user_id = %s
            """,
            (user_id,),
            fetch="one"
        )

        return self._row_to_student(row)

    def get_student_by_id(
        self,
        student_id
    ):
        """Get student using student ID."""

        row = self._execute(
            """
            SELECT *
            FROM students
            WHERE id = %s
            """,
            (student_id,),
            fetch="one"
        )

        return self._row_to_student(row)

    def student_exists(
        self,
        student_id
    ):

        row = self._execute(
            """
            SELECT id
            FROM students
            WHERE id = %s
            """,
            (student_id,),
            fetch="one"
        )

        return row is not None

    def get_all_students(self):

        rows = self._execute(
            """
            SELECT
                s.*,
                u.full_name,
                u.email,
                u.department,
                u.year
            FROM students s
            JOIN users u
                ON s.user_id = u.id
            WHERE u.role = 'student'
            ORDER BY u.full_name ASC
            """,
            fetch="all"
        )

        students = []

        for row in rows or []:

            student = self._row_to_student(
                row
            )

            if student:

                student.name = row.get(
                    "full_name"
                )

                student.full_name = row.get(
                    "full_name"
                )

                student.email = row.get(
                    "email"
                )

                student.department = row.get(
                    "department"
                )

                student.year = row.get(
                    "year"
                )

                students.append(student)

        return students

    def get_total_students(self):

        row = self._execute(
            """
            SELECT COUNT(*) AS total
            FROM students s
            JOIN users u
                ON s.user_id = u.id
            WHERE u.role = 'student'
            """,
            fetch="one"
        )

        return row["total"] if row else 0

    def update_student(
        self,
        student_id,
        **kwargs
    ):
        """Update student profile information."""

        allowed_fields = [
            "age",
            "gender",
            "semester",
            "attendance",
            "cgpa",
            "stress_level",
            "sleep_hours",
            "social_activity"
        ]

        updates = {}

        for key, value in kwargs.items():

            if key in allowed_fields:
                updates[key] = value

        if not updates:
            return False

        set_clause = ", ".join(
            f"{field} = %s"
            for field in updates
        )

        values = list(
            updates.values()
        )

        values.append(student_id)

        self._execute(
            f"""
            UPDATE students
            SET {set_clause}
            WHERE id = %s
            """,
            values,
            commit=True
        )

        return True

    def _row_to_student(self, row):

        if not row:
            return None

        return Student(
            id=row["id"],
            user_id=row["user_id"],
            age=row.get("age"),
            gender=row.get("gender"),
            semester=row.get("semester"),
            attendance=row.get("attendance"),
            cgpa=row.get("cgpa"),
            stress_level=row.get("stress_level"),
            sleep_hours=row.get("sleep_hours"),
            social_activity=row.get("social_activity")
        )

    def get_high_risk_students(self):

        rows = self._execute(
            """
            SELECT
                s.id,
                s.user_id,
                u.full_name,
                u.email,
                u.department,
                p.final_emotion,
                p.risk_level,
                p.created_at
            FROM predictions p
            JOIN students s
                ON p.student_id = s.id
            JOIN users u
                ON s.user_id = u.id
            WHERE p.risk_level = 'High Risk'
            ORDER BY p.created_at DESC
            """,
            fetch="all"
        )

        students = []
        seen = set()

        for row in rows or []:

            student_id = row["id"]

            if student_id in seen:
                continue

            seen.add(student_id)

            student = self._row_to_student(
                {
                    "id": row["id"],
                    "user_id": row["user_id"],
                    "age": None,
                    "gender": None,
                    "semester": None,
                    "attendance": None,
                    "cgpa": None,
                    "stress_level": None,
                    "sleep_hours": None,
                    "social_activity": None
                }
            )

            student.name = row.get(
                "full_name"
            )

            student.full_name = row.get(
                "full_name"
            )

            student.email = row.get(
                "email"
            )

            student.department = row.get(
                "department"
            )

            student.final_emotion = row.get(
                "final_emotion"
            )

            student.risk_level = row.get(
                "risk_level"
            )

            student.created_at = row.get(
                "created_at"
            )

            students.append(student)

        return students

    # ==================================================================
    # PREDICTION OPERATIONS
    # ==================================================================

    def save_prediction(
        self,
        student_id,
        prediction_type,
        final_emotion,
        risk_level,
        confidence_score,
        text_emotion=None,
        speech_emotion=None,
        behavior_emotion=None,
        input_text=None,
        recommendations=None
    ):

        return self._execute(
            """
            INSERT INTO predictions
            (
                student_id,
                prediction_type,
                text_emotion,
                speech_emotion,
                behavior_emotion,
                final_emotion,
                risk_level,
                confidence_score,
                input_text,
                recommendations
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
            """,
            (
                student_id,
                prediction_type,
                text_emotion,
                speech_emotion,
                behavior_emotion,
                final_emotion,
                risk_level,
                confidence_score,
                input_text,
                recommendations
            ),
            commit=True
        )

    def get_predictions_by_student(
        self,
        student_id,
        limit=20
    ):

        rows = self._execute(
            """
            SELECT *
            FROM predictions
            WHERE student_id = %s
            ORDER BY created_at DESC
            LIMIT %s
            """,
            (
                student_id,
                int(limit)
            ),
            fetch="all"
        )

        return [
            self._row_to_prediction(row)
            for row in (rows or [])
        ]

    def get_all_predictions(
        self,
        limit=100
    ):

        rows = self._execute(
            """
            SELECT *
            FROM predictions
            ORDER BY created_at DESC
            LIMIT %s
            """,
            (int(limit),),
            fetch="all"
        )

        return [
            self._row_to_prediction(row)
            for row in (rows or [])
        ]

    def get_prediction_by_id(
        self,
        prediction_id
    ):

        row = self._execute(
            """
            SELECT *
            FROM predictions
            WHERE id = %s
            """,
            (prediction_id,),
            fetch="one"
        )

        return self._row_to_prediction(row)

    def get_latest_prediction(
        self,
        student_id
    ):

        row = self._execute(
            """
            SELECT *
            FROM predictions
            WHERE student_id = %s
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (student_id,),
            fetch="one"
        )

        return self._row_to_prediction(row)

    def get_risk_counts(self):

        rows = self._execute(
            """
            SELECT
                risk_level,
                COUNT(*) AS total
            FROM predictions
            GROUP BY risk_level
            """,
            fetch="all"
        )

        counts = {
            "Low Risk": 0,
            "Medium Risk": 0,
            "High Risk": 0
        }

        for row in rows or []:

            risk = row.get(
                "risk_level"
            )

            if risk in counts:
                counts[risk] = row["total"]

        return counts

    def get_emotion_counts(self):

        rows = self._execute(
            """
            SELECT
                final_emotion,
                COUNT(*) AS total
            FROM predictions
            GROUP BY final_emotion
            ORDER BY total DESC
            """,
            fetch="all"
        )

        return {
            row["final_emotion"]: row["total"]
            for row in (rows or [])
        }

    def get_student_emotion_distribution(
        self,
        student_id
    ):

        rows = self._execute(
            """
            SELECT
                final_emotion,
                COUNT(*) AS total
            FROM predictions
            WHERE student_id = %s
            GROUP BY final_emotion
            """,
            (student_id,),
            fetch="all"
        )

        return {
            row["final_emotion"]: row["total"]
            for row in (rows or [])
        }

    def get_recent_predictions(
        self,
        days=14
    ):

        rows = self._execute(
            """
            SELECT
                DATE(created_at) AS prediction_date,
                COUNT(*) AS total
            FROM predictions
            WHERE created_at >=
                DATE_SUB(
                    CURDATE(),
                    INTERVAL %s DAY
                )
            GROUP BY DATE(created_at)
            ORDER BY DATE(created_at)
            """,
            (int(days),),
            fetch="all"
        )

        return [
            {
                "date": row["prediction_date"],
                "count": row["total"]
            }
            for row in (rows or [])
        ]

    def _row_to_prediction(
        self,
        row
    ):

        if not row:
            return None

        return Prediction(
            id=row["id"],
            student_id=row["student_id"],
            prediction_type=row["prediction_type"],
            text_emotion=row.get(
                "text_emotion"
            ),
            speech_emotion=row.get(
                "speech_emotion"
            ),
            behavior_emotion=row.get(
                "behavior_emotion"
            ),
            final_emotion=row.get(
                "final_emotion"
            ),
            risk_level=row.get(
                "risk_level"
            ),
            confidence_score=row.get(
                "confidence_score"
            ),
            input_text=row.get(
                "input_text"
            ),
            recommendations=row.get(
                "recommendations"
            ),
            created_at=row.get(
                "created_at"
            )
        )

    # ==================================================================
    # ALERT OPERATIONS
    # ==================================================================

    def create_alert(
        self,
        student_id,
        message,
        severity
    ):

        return self._execute(
            """
            INSERT INTO alerts
            (
                student_id,
                message,
                severity
            )
            VALUES
            (
                %s,
                %s,
                %s
            )
            """,
            (
                student_id,
                message,
                severity
            ),
            commit=True
        )

    def get_all_alerts(self):

        rows = self._execute(
            """
            SELECT
                a.*,
                u.full_name,
                u.email,
                u.department
            FROM alerts a
            JOIN students s
                ON a.student_id = s.id
            JOIN users u
                ON s.user_id = u.id
            ORDER BY a.created_at DESC
            """,
            fetch="all"
        )

        alerts = []

        for row in rows or []:

            alert = self._row_to_alert(
                row
            )

            if alert:

                alert.student_name = row.get(
                    "full_name"
                )

                alert.email = row.get(
                    "email"
                )

                alert.department = row.get(
                    "department"
                )

                alerts.append(alert)

        return alerts

    def get_unread_alert_count(self):

        row = self._execute(
            """
            SELECT COUNT(*) AS total
            FROM alerts
            WHERE status = 'unread'
            """,
            fetch="one"
        )

        return row["total"] if row else 0

    def mark_alert_read(
        self,
        alert_id
    ):

        self._execute(
            """
            UPDATE alerts
            SET status = 'read'
            WHERE id = %s
            """,
            (alert_id,),
            commit=True
        )

        return True

    def mark_all_alerts_read(self):

        self._execute(
            """
            UPDATE alerts
            SET status = 'read'
            WHERE status = 'unread'
            """,
            commit=True
        )

        return True

    def _row_to_alert(
        self,
        row
    ):

        if not row:
            return None

        return Alert(
            id=row["id"],
            student_id=row["student_id"],
            message=row["message"],
            severity=row["severity"],
            status=row["status"],
            created_at=row["created_at"]
        )

    # =============================================================================
# AI COUNSELOR / CHAT OPERATIONS
# =============================================================================

    def save_chat_message(
        self,
        student_id,
        user_message,
        ai_response
    ):
        """
        Save one complete AI Counselor conversation.

        Database structure:
            student_id
            user_message
            ai_response
        """

        row_id = self._execute(
            """
            INSERT INTO chat_history
            (
                student_id,
                user_message,
                ai_response
            )
            VALUES
            (
                %s,
                %s,
                %s
            )
            """,
            (
                student_id,
                user_message,
                ai_response
            ),
            commit=True
        )

        return row_id is not None


    def get_chat_history(
        self,
        student_id,
        limit=50
    ):
        """
        Get previous AI Counselor conversations
        for one student.

        Results are returned in chronological order.
        """

        try:
            limit = int(limit)
        except (TypeError, ValueError):
            limit = 50

        limit = max(
            1,
            min(limit, 200)
        )

        rows = self._execute(
            f"""
            SELECT
                id,
                student_id,
                user_message,
                ai_response,
                created_at
            FROM chat_history
            WHERE student_id = %s
            ORDER BY created_at ASC
            LIMIT {limit}
            """,
            (student_id,),
            fetch="all"
        )

        return rows or []


    def get_chat_message_count(
        self,
        student_id
    ):
        """
        Return total number of counselor
        conversations for a student.
        """

        row = self._execute(
            """
            SELECT COUNT(*) AS total
            FROM chat_history
            WHERE student_id = %s
            """,
            (student_id,),
            fetch="one"
        )

        return row["total"] if row else 0


    def clear_chat_history(
        self,
        student_id
    ):
        """
        Delete all AI Counselor conversations
        belonging to the specified student.
        """

        conn = None
        cursor = None

        try:

            conn = self._get_conn()

            cursor = conn.cursor()

            cursor.execute(
                """
                DELETE FROM chat_history
                WHERE student_id = %s
                """,
                (student_id,)
            )

            deleted_count = cursor.rowcount

            conn.commit()

            print(
                f"[AI COUNSELOR] Cleared "
                f"{deleted_count} chat records "
                f"for student {student_id}"
            )

            return True

        except mysql.connector.Error as e:

            if conn:
                conn.rollback()

            print(
                f"[AI COUNSELOR] "
                f"Clear chat error: {e}"
            )

            return False

        except Exception as e:

            if conn:
                conn.rollback()

            print(
                f"[AI COUNSELOR] "
                f"Unexpected clear error: {e}"
            )

            return False

        finally:

            if cursor:
                cursor.close()

            if conn:
                conn.close()

    # ==================================================================
    # DASHBOARD STATISTICS
    # ==================================================================

    def get_dashboard_stats(self):

        row = self._execute(
            """
            SELECT COUNT(*) AS total
            FROM students
            """,
            fetch="one"
        )

        total_students = (
            row["total"]
            if row
            else 0
        )

        row = self._execute(
            """
            SELECT COUNT(*) AS total
            FROM predictions
            WHERE created_at >=
                DATE_SUB(
                    CURDATE(),
                    INTERVAL 7 DAY
                )
            """,
            fetch="one"
        )

        weekly_sessions = (
            row["total"]
            if row
            else 0
        )

        row = self._execute(
            """
            SELECT COUNT(*) AS total
            FROM predictions
            WHERE risk_level = 'High Risk'
            AND created_at >=
                DATE_SUB(
                    CURDATE(),
                    INTERVAL 7 DAY
                )
            """,
            fetch="one"
        )

        high_risk_count = (
            row["total"]
            if row
            else 0
        )

        row = self._execute(
            """
            SELECT COUNT(*) AS total
            FROM alerts
            WHERE status = 'unread'
            """,
            fetch="one"
        )

        unread_alerts = (
            row["total"]
            if row
            else 0
        )

        emotion_rows = self._execute(
            """
            SELECT
                final_emotion,
                COUNT(*) AS total
            FROM predictions
            GROUP BY final_emotion
            """,
            fetch="all"
        )

        emotion_distribution = {
            row["final_emotion"]: row["total"]
            for row in (emotion_rows or [])
        }

        daily_rows = self._execute(
            """
            SELECT
                DATE(created_at)
                AS prediction_date,
                COUNT(*) AS total
            FROM predictions
            WHERE created_at >=
                DATE_SUB(
                    CURDATE(),
                    INTERVAL 14 DAY
                )
            GROUP BY DATE(created_at)
            ORDER BY DATE(created_at)
            """,
            fetch="all"
        )

        daily_sessions = [
            {
                "date": row["prediction_date"],
                "count": row["total"]
            }
            for row in (daily_rows or [])
        ]

        return {
            "total_students": total_students,
            "weekly_sessions": weekly_sessions,
            "high_risk_count": high_risk_count,
            "unread_alerts": unread_alerts,
            "emotion_distribution": emotion_distribution,
            "daily_sessions": daily_sessions
        }