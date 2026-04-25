"""
Rule-based Bloom and difficulty classification.
Matched exactly to frontend bloom_level and difficulty string values.
"""

BLOOM_VERBS = {
    "Remember":    ["define","list","state","name","recall","identify","label","memorize","repeat","recognize"],
    "Understand":  ["explain","describe","summarize","interpret","classify","compare","paraphrase","discuss"],
    "Apply":       ["solve","compute","derive","calculate","implement","write","use","demonstrate","apply"],
    "Analyze":     ["analyze","differentiate","compare","examine","break","distinguish","inspect","contrast"],
    "Evaluate":    ["evaluate","justify","judge","assess","critique","appraise","argue","defend","prioritize"],
    "Create":      ["design","develop","construct","create","formulate","build","plan","produce","generate"],
}

def classify_bloom(text: str) -> str:
    lower = text.lower()
    for level, verbs in BLOOM_VERBS.items():
        for verb in verbs:
            if lower.startswith(verb) or f" {verb} " in lower:
                return level
    return "Remember"

def classify_difficulty(marks: float) -> str:
    if marks is None:
        return "Medium"
    if marks <= 2:
        return "Easy"
    if marks <= 8:
        return "Medium"
    return "Hard"
