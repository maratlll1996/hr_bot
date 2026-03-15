def run_llm(answers: dict) -> dict:
    # Заглушка для первого запуска end-to-end
    # Позже подключим Qwen и будем извлекать структуру + summary
    return {
        "summary": "LLM disabled (stub).",
        "extracted": {
            "role": None,
            "stack": [],
            "tasks": [],
            "results": [],
        }
    }
