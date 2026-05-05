# analytics/feedback.py

import re

FILLERS = {"um", "uh", "like", "you know", "sort of", "basically", "actually", "literally"}
HEDGES = {"maybe", "perhaps", "i think", "i guess", "possibly", "probably", "kind of"}

def compute_feedback(answer: str) -> dict:
    text = (answer or "").strip().lower()
    words = re.findall(r"\b[\w']+\b", text)
    length = max(len(words), 1)

    filler_count = sum(len(re.findall(r'\b' + re.escape(f) + r'\b', text)) for f in FILLERS)
    hedge_count = sum(len(re.findall(r'\b' + re.escape(h) + r'\b', text)) for h in HEDGES)

    # Clarity: fewer fillers, fewer run-ons, some structure markers
    sentences = re.split(r"[.!?]+", text)
    avg_sentence_len = sum(len(s.split()) for s in sentences if s.strip()) / max(len([s for s in sentences if s.strip()]), 1)
    has_struct_markers = any(re.search(r'\b' + k + r'\b', text) for k in ["first", "second", "then", "finally", "because", "therefore"])
    clarity_penalty = min(0.5, filler_count / max(length * 0.2, 1))
    clarity = max(0.1, 1.0 - clarity_penalty - (avg_sentence_len / 40.0) + (0.1 if has_struct_markers else 0.0))
    clarity = min(max(clarity, 0.0), 1.0)

    # Confidence: fewer hedges, assertive verbs, first-person ownership
    ownership = sum(len(re.findall(r'\b' + p + r'\b', text)) for p in ["i", "my", "we"])
    assertive_markers = sum(len(re.findall(r'\b' + v + r'\b', text)) for v in ["implemented", "designed", "led", "shipped", "optimized"])
    
    # Tweak the confidence math to be more realistic and not artificially hit 100% instantly
    ownership_bonus = min(0.2, ownership / max(length * 0.2, 1))
    assertive_bonus = min(0.3, assertive_markers / max(length * 0.05, 1))
    hedge_penalty = min(0.5, hedge_count / max(length * 0.1, 1))
    
    # Base confidence starts at 0.7, modified by bonuses/penalties
    confidence = max(0.1, 0.7 - hedge_penalty + ownership_bonus + assertive_bonus)
    confidence = min(max(confidence, 0.0), 1.0)

    # Structure: presence of STAR-like flow
    has_s = any(re.search(r'\b' + k + r'\b', text) for k in ["situation", "context", "problem"])
    has_t = any(re.search(r'\b' + k + r'\b', text) for k in ["task", "goal", "objective"])
    has_a = any(re.search(r'\b' + k + r'\b', text) for k in ["action", "implemented", "i did", "we did"])
    has_r = any(re.search(r'\b' + k + r'\b', text) for k in ["result", "outcome", "impact"])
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
