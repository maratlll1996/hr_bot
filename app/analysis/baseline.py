import re

def run_baseline(answers: dict) -> dict:
    """
    Простейшие эвристики "конкретики" (для прототипа):
    - длина текста
    - наличие чисел/метрик
    - наличие слов про результат
    """
    text = "\n".join(str(v) for v in answers.values() if v)

    numbers = len(re.findall(r"\d+", text))
    has_result_words = bool(
        re.search(r"\b(результат|достиг|увелич|сниз|оптимиз|ускорил|сократил)\b", text, re.I)
    )
    length = len(text)

    score = min(1.0, 0.2 + numbers * 0.12 + (0.4 if has_result_words else 0.0) + (0.0003 * length))

    return {
        "text_length": length,
        "numbers_count": numbers,
        "has_result_words": has_result_words,
        "specificity_score_0_1": round(score, 3),
    }

