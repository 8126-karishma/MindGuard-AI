"""
MindGuard AI
Recommendation Engine

Generates personalized mental health recommendations.
"""

from typing import List
import random


class RecommendationEngine:

    @staticmethod
    def generate(
        emotion="neutral",
        risk_level="low",
        attendance=100,
        sleep_hours=8,
        stress_level=1,
        social_activity=10,
        wellness_score=100
    ) -> List[str]:

        recommendations = []

        emotion = (emotion or "neutral").lower()
        risk_level = (risk_level or "low").lower()

        # --------------------------------------------------
        # Emotion-Based Recommendations
        # --------------------------------------------------

        emotion_map = {

            "happy": [
                "Keep maintaining your positive mindset.",
                "Continue your healthy daily routine.",
                "Share your positivity with others.",
                "Maintain a balanced academic schedule."
            ],

            "neutral": [
                "Practice mindfulness for 10 minutes daily.",
                "Stay socially connected.",
                "Maintain a healthy routine."
            ],

            "stress": [
                "Practice deep breathing exercises.",
                "Take 10-minute breaks while studying.",
                "Avoid continuous study sessions.",
                "Listen to calming music.",
                "Reduce unnecessary screen time."
            ],

            "stressed": [
                "Practice meditation.",
                "Go for a short walk.",
                "Talk with a trusted friend.",
                "Manage your study schedule."
            ],

            "anxiety": [
                "Try box breathing for five minutes.",
                "Avoid overthinking future events.",
                "Practice mindfulness meditation.",
                "Talk to someone you trust.",
                "Limit caffeine intake."
            ],

            "anxious": [
                "Write your thoughts in a journal.",
                "Take slow deep breaths.",
                "Focus on one task at a time."
            ],

            "sad": [
                "Spend time with family.",
                "Listen to uplifting music.",
                "Exercise for at least 20 minutes.",
                "Engage in your favorite hobby.",
                "Avoid isolation."
            ],

            "angry": [
                "Take a short walk before reacting.",
                "Practice controlled breathing.",
                "Drink water and relax.",
                "Identify what triggered your anger."
            ],

            "depressed": [
                "Please speak with a counselor.",
                "Avoid staying alone for long periods.",
                "Maintain regular meals.",
                "Seek professional mental health support."
            ]
        }

        recommendations.extend(
            emotion_map.get(
                emotion,
                ["Maintain a healthy lifestyle."]
            )
        )

        # --------------------------------------------------
        # Attendance
        # --------------------------------------------------

        if attendance < 60:
            recommendations.extend([
                "Improve your class attendance.",
                "Meet your faculty mentor.",
                "Avoid skipping lectures."
            ])

        elif attendance < 75:
            recommendations.append(
                "Try maintaining at least 80% attendance."
            )

        # --------------------------------------------------
        # Sleep
        # --------------------------------------------------

        if sleep_hours < 5:
            recommendations.extend([
                "Sleep at least 7 hours every night.",
                "Avoid using your phone before bed.",
                "Maintain a regular sleep schedule."
            ])

        elif sleep_hours < 7:
            recommendations.append(
                "Increase your sleeping time slightly."
            )

        # --------------------------------------------------
        # Stress
        # --------------------------------------------------

        if stress_level >= 9:
            recommendations.extend([
                "Consider consulting a counselor.",
                "Practice yoga or meditation.",
                "Take regular study breaks."
            ])

        elif stress_level >= 7:
            recommendations.extend([
                "Reduce your workload temporarily.",
                "Spend time outdoors."
            ])

        elif stress_level >= 5:
            recommendations.append(
                "Practice relaxation techniques daily."
            )

        # --------------------------------------------------
        # Social Activity
        # --------------------------------------------------

        if social_activity <= 3:
            recommendations.extend([
                "Spend more time with friends.",
                "Join college clubs or activities.",
                "Talk with family regularly."
            ])

        elif social_activity <= 5:
            recommendations.append(
                "Increase positive social interactions."
            )

        # --------------------------------------------------
        # Risk Level
        # --------------------------------------------------

        if risk_level == "high":

            recommendations.extend([
                "Schedule a counseling session immediately.",
                "Share your feelings with someone you trust.",
                "Do not ignore persistent emotional distress.",
                "Avoid isolation."
            ])

        elif risk_level == "medium":

            recommendations.extend([
                "Monitor your emotions daily.",
                "Practice stress management regularly."
            ])

        # --------------------------------------------------
        # Wellness Score
        # --------------------------------------------------

        if wellness_score < 40:

            recommendations.extend([
                "Your wellness score is critically low.",
                "Please seek professional support."
            ])

        elif wellness_score < 60:

            recommendations.extend([
                "Focus on improving your lifestyle habits.",
                "Follow your daily wellness routine."
            ])

        elif wellness_score >= 90:

            recommendations.append(
                "Excellent mental wellness. Keep it up!"
            )

        # --------------------------------------------------
        # Daily Healthy Habits
        # --------------------------------------------------

        daily_habits = [

            "Drink at least 2 liters of water.",

            "Exercise for 30 minutes.",

            "Take breaks every hour while studying.",

            "Eat healthy meals.",

            "Maintain proper posture while studying.",

            "Avoid excessive social media.",

            "Spend time in nature.",

            "Practice gratitude before sleeping.",

            "Read a motivational book.",

            "Sleep before 11 PM."
        ]

        recommendations.extend(
            random.sample(daily_habits, 3)
        )

        # --------------------------------------------------
        # Remove Duplicates
        # --------------------------------------------------

        unique = []

        for item in recommendations:

            if item not in unique:

                unique.append(item)

        return unique

    @staticmethod
    def emergency_message(risk_level):

        if str(risk_level).lower() != "high":

            return None

        return (
            "⚠ High mental health risk detected.\n"
            "Please contact your counselor, teacher, "
            "or trusted family member if these feelings continue."
        )