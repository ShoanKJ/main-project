# analytics/ai_feedback.py

import json
import time
import requests
from django.conf import settings

# Models to try in order (fallback chain)
GEMINI_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.0-flash",
]


def evaluate_with_ai(questions_and_answers: list, role: str, seniority: str) -> list:
    """
    Uses Google Gemini AI to evaluate interview answers like ChatGPT.
    
    Args:
        questions_and_answers: list of dicts with 'question', 'answer', 'category'
        role: interview role (e.g., "Django Developer")
        seniority: level (e.g., "junior", "mid", "senior")
    
    Returns:
        list of dicts with AI evaluation for each answer
    """
    api_key = getattr(settings, "GEMINI_API_KEY", "")
    if not api_key:
        return None  # Fallback to heuristic scoring

    # Build a single prompt for all questions
    qa_text = ""
    for i, qa in enumerate(questions_and_answers, 1):
        qa_text += f"\n--- Question {i} [{qa['category']}] ---\n"
        qa_text += f"Q: {qa['question']}\n"
        qa_text += f"A: {qa['answer']}\n"

    prompt = f"""You are an expert interview evaluator. You are evaluating answers for a {seniority}-level {role} interview.

Evaluate each answer below. For EACH answer, provide:
1. "verdict": either "Correct", "Partially Correct", or "Incorrect"
2. "score": a number from 0 to 100
3. "explanation": 2-3 sentences explaining why the answer is good or bad, what was missed, and what was done well
4. "correct_answer": a brief ideal answer (2-3 sentences showing what a perfect answer would include)
5. "improvement": one specific tip to improve this answer

{qa_text}

IMPORTANT: Return your response as a valid JSON array with exactly {len(questions_and_answers)} objects forming the evaluations, in the same order as the questions. Each object should have these exact keys: "verdict", "score", "explanation", "correct_answer", "improvement"

Return ONLY the JSON array, no other text, no markdown code blocks."""

    payload = {
        "contents": [{
            "parts": [{"text": prompt}]
        }],
        "generationConfig": {
            "temperature": 0.3,
            "maxOutputTokens": 4096,
        }
    }

    # Try each model with retry
    for model in GEMINI_MODELS:
        for attempt in range(2):  # 2 attempts per model
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
                
                response = requests.post(url, json=payload, timeout=30)
                
                if response.status_code == 429:
                    # Rate limited - wait and retry
                    print(f"Rate limited on {model}, attempt {attempt+1}. Waiting...")
                    time.sleep(2)
                    continue
                
                if response.status_code != 200:
                    print(f"Gemini API error ({model}): {response.status_code} - {response.text[:200]}")
                    break  # Try next model

                data = response.json()
                
                # Extract text from response
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                
                # Clean up response (remove markdown code blocks if present)
                text = text.strip()
                if text.startswith("```"):
                    # Remove ```json or ``` at the start
                    text = text.split("\n", 1)[1] if "\n" in text else text[3:]
                if text.endswith("```"):
                    text = text.rsplit("```", 1)[0]
                text = text.strip()

                evaluations = json.loads(text)
                
                # Validate structure
                if not isinstance(evaluations, list):
                    print(f"AI returned non-list: {text[:100]}")
                    break  # Try next model
                    
                for ev in evaluations:
                    ev.setdefault("verdict", "Unknown")
                    ev.setdefault("score", 50)
                    ev.setdefault("explanation", "No evaluation available.")
                    ev.setdefault("correct_answer", "")
                    ev.setdefault("improvement", "")
                    # Ensure score is an int
                    try:
                        ev["score"] = int(ev["score"])
                    except (ValueError, TypeError):
                        ev["score"] = 50

                print(f"AI evaluation successful using {model}")
                return evaluations

            except json.JSONDecodeError as e:
                print(f"AI JSON parse error ({model}): {e}")
                break  # Try next model
            except Exception as e:
                print(f"AI evaluation error ({model}, attempt {attempt+1}): {e}")
                if attempt == 0:
                    time.sleep(1)
                continue

    print("All AI models failed, falling back to heuristic scoring")
    return None
