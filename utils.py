# utils.py
import re

def check_password_strength(password):
    """
    Returns (strength_label, color, feedback_list)
    strength_label: 'Strong', 'Medium', 'Weak'
    color: 'green', 'orange', 'red'
    feedback_list: list of missing requirements (empty if strong)
    """
    strength = 0
    feedback = []

    if len(password) >= 8:
        strength += 1
    else:
        feedback.append("at least 8 characters")

    if re.search(r"[A-Z]", password):
        strength += 1
    else:
        feedback.append("at least one uppercase letter")

    if re.search(r"[a-z]", password):
        strength += 1
    else:
        feedback.append("at least one lowercase letter")

    if re.search(r"[@#$%^&*]", password):
        strength += 1
    else:
        feedback.append("at least one special character (@#$%^&*)")

    if re.search(r"\d", password):
        strength += 1
    else:
        feedback.append("at least one number")

    if strength == 5:
        return "Strong", "green", []
    elif strength >= 3:
        return "Medium", "orange", feedback
    else:
        return "Weak", "red", feedback