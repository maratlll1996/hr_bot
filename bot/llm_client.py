import os
from dotenv import load_dotenv
from huggingface_hub import InferenceClient

load_dotenv()

HF_TOKEN = os.getenv("HF_TOKEN")
MODEL = os.getenv("HF_MODEL", "Qwen/Qwen3-4B-Instruct-2507")

if not HF_TOKEN:
    raise RuntimeError("HF_TOKEN missing in .env")

client = InferenceClient(api_key=HF_TOKEN)


def llm_chat(messages, max_tokens=120, temperature=0.2):
    completion = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
    )

    return completion.choices[0].message.content


def generate_question(vacancy_text: str, resume_text: str, history: list, step: int) -> str:

    system = (
        "Ты помощник рекрутера. Сгенерируй ОДИН следующий вопрос "
        "для интервью по проектному опыту. "
        "Вопрос должен быть коротким и конкретным."
    )

    hist = "\n".join(
        [f"Q:{h.get('q','')} A:{h.get('a','')}" for h in history[-4:]]
    )

    user = f"""
Вакансия:
{vacancy_text[:1500]}

Резюме:
{resume_text[:1500]}

История:
{hist}

Шаг интервью: {step}

Сгенерируй следующий вопрос.
"""

    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]

    q = llm_chat(messages, max_tokens=60)

    q = q.strip().strip('"')

    if not q:
        q = "Расскажите подробнее о вашей роли в проекте."

    return q