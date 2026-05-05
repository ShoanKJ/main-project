# analytics/feedback.py

import re

FILLERS = {"um", "uh", "like", "you know", "sort of", "basically", "actually", "literally"}
HEDGES = {"maybe", "perhaps", "i think", "i guess", "possibly", "probably", "kind of"}

def compute_feedback(answer: str) -> dict:
    text = (answer or "").strip().lower()
    words = re.findall(r"\b[\w']+\b", text)
    length = max(len(words), 1)

    filler_count = sum(text.count(f) for f in FILLERS)
    hedge_count = sum(text.count(h) for h in HEDGES)

    # Clarity: fewer fillers, fewer run-ons, some structure markers
    sentences = re.split(r"[.!?]+", text)
    avg_sentence_len = sum(len(s.split()) for s in sentences if s.strip()) / max(len([s for s in sentences if s.strip()]), 1)
    has_struct_markers = any(k in text for k in ["first", "second", "then", "finally", "because", "therefore"])
    clarity = max(0.1, 1.0 - (filler_count / (length * 0.5)) - (avg_sentence_len / 40.0) + (0.1 if has_struct_markers else 0.0))
    clarity = min(max(clarity, 0.0), 1.0)

    # Confidence: fewer hedges, assertive verbs, first-person ownership
    ownership = sum(text.count(p) for p in ["i", "my", "we"])
    assertive_markers = sum(text.count(v) for v in ["implemented", "designed", "led", "shipped", "optimized"])
    confidence = max(0.1, 1.0 - (hedge_count / (length * 0.5)) + (ownership / (length * 0.1)) + (assertive_markers / (length * 0.05)))
    confidence = min(max(confidence, 0.0), 1.0)

    # Structure: presence of STAR-like flow
    has_s = any(k in text for k in ["situation", "context", "problem"])
    has_t = any(k in text for k in ["task", "goal", "objective"])
    has_a = any(k in text for k in ["action", "implemented", "i did", "we did"])
    has_r = any(k in text for k in ["result", "outcome", "impact"])
    structure = 0.25 * sum([has_s, has_t, has_a, has_r])

    tips = []
    if filler_count > 0:
        tips.append("Reduce filler words (um, like, you know) to improve clarity.")
    if hedge_count > 0:
        tips.append("Limit hedging language (maybe, I think) to sound more confident.")
    if not has_struct_markers:
        tips.append("Use signposting (First, Then, Finally) for clearer structure.")
    if structure < 0.75:
        tips.append("Frame answers with STAR: Situation, Task, Action, Result.")
    if assertive_markers == 0:
        tips.append("Use assertive verbs (implemented, designed, led) to show ownership.")

    return {
        "clarity_score": round(clarity, 3),
        "confidence_score": round(confidence, 3),
        "structure_score": round(structure, 3),
        "tips": tips[:4],
    }
