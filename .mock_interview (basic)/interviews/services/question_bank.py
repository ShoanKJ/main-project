# interviews/services/question_bank.py

DEFAULT_QUESTIONS = {
    "Django Developer": {
        "technical": [
            "Explain how Django's ORM handles transactions and when you'd use select_related vs prefetch_related.",
            "How would you design a scalable API with DRF for real-time updates?",
            "Describe how you'd debug N+1 queries in a production app.",
        ],
        "behavioral": [
            "Tell me about a time you refactored a complex module without breaking production.",
            "Describe a situation where you had to balance delivery speed with code quality.",
        ],
        "system": [
            "Design an admin dashboard for dynamic analytics with role-based access control.",
        ],
    },
    "General Software Engineer": {
        "technical": [
            "Walk through how you'd design a rate limiter for an API.",
            "Explain CAP theorem trade-offs in distributed systems.",
        ],
        "behavioral": [
            "Tell me about a time you handled conflicting stakeholder priorities.",
        ],
        "system": [
            "Design a logging pipeline with alerting for anomalies.",
        ],
    },
}

def sample_questions(role: str, count: int = 5):
    bank = DEFAULT_QUESTIONS.get(role, DEFAULT_QUESTIONS["General Software Engineer"])
    merged = bank["technical"] + bank["behavioral"] + bank["system"]
    merged = merged[:count] if count <= len(merged) else merged
    return [{"category": "technical" if i < len(bank["technical"]) else "behavioral", "text": q} for i, q in enumerate(merged)]
