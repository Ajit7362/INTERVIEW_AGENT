"""
Role catalog for the Interview Prep Agent.
Roles are grouped by category so the frontend can render a browsable picker.
The role is passed to the LLM as free text, so ANY role works even if not
listed here — this list just powers a nice curated picker UI.
"""

ROLE_CATEGORIES = {
    "Engineering & Tech": [
        "Software Development Engineer (SDE)",
        "Machine Learning Engineer",
        "Data Scientist",
        "Data Analyst",
        "Backend Developer",
        "Frontend / Full-Stack Developer",
        "DevOps / Cloud Engineer",
        "QA / Test Engineer",
    ],
    "Product & Design": [
        "Product Manager",
        "UI/UX Designer",
        "Business Analyst",
    ],
    "Business & Management": [
        "Marketing", 
        "Sales / Business Development",
        "Consulting",
        "Operations Manager",
        "Project Manager",
    ],
    "Finance & Support": [
        "Finance / Accounting",
        "Human Resources (HR)",
        "Customer Support / Success",
    ],
}

ALL_ROLES = [role for roles in ROLE_CATEGORIES.values() for role in roles]
