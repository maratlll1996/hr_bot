import os
import json
import time
import requests
from dotenv import load_dotenv

import vk_api
from vk_api.longpoll import VkLongPoll, VkEventType
from huggingface_hub import InferenceClient

load_dotenv()

# ---------- ENV ----------
VK_TOKEN = os.getenv("VK_BOT_TOKEN")
BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:5000/api/interview/submit")

HF_TOKEN = os.getenv("HF_TOKEN")
HF_MODEL = os.getenv("HF_MODEL", "Qwen/Qwen3-4B-Instruct-2507")

if not VK_TOKEN:
    raise RuntimeError("VK_BOT_TOKEN is missing in .env")
if not HF_TOKEN:
    raise RuntimeError("HF_TOKEN is missing in .env")

# ---------- LOAD DATA ----------
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
RESUME_PATH = os.path.join(DATA_DIR, "resume.txt")
VACANCY_PATH = os.path.join(DATA_DIR, "vacancy.txt")


def load_text(path: str) -> str:
    if not os.path.exists(path):
        return ""
    with open(path, "r", encoding="utf-8") as f:
        return f.read().strip()


RESUME_TEXT = load_text(RESUME_PATH)
VACANCY_TEXT = load_text(VACANCY_PATH)

# ---------- HF CLIENT ----------
hf_client = InferenceClient(api_key=HF_TOKEN)


def hf_chat(messages, temperature=0.2, max_tokens=140):
    """
    HuggingFace Inference Providers: OpenAI-like chat.completions.create
    ВАЖНО: тут НЕТ timeout в сигнатуре — не передаем его.
    """
    completion = hf_client.chat.completions.create(
        model=HF_MODEL,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return completion.choices[0].message.content


# ---------- LLM LOGIC ----------
def generate_question(vacancy_text: str, resume_text: str, answers: dict, step: int) -> str:

    step_name = INTERVIEW_STEPS[step]

    asked_questions = "\n".join(
        [f"- {q}" for q in answers.keys()]
    )

    system = (
        "Ты HR-интервьюер. "
        "Твоя задача — задать ОДИН новый вопрос кандидату. "
        "Вопрос должен соответствовать текущему этапу интервью. "
        "НЕЛЬЗЯ повторять предыдущие вопросы."
    )

    user = f"""
Вакансия:
{vacancy_text[:2000]}

Резюме:
{resume_text[:2000]}

Текущий этап интервью:
{step_name}

Уже заданные темы:
{asked_questions}

Сгенерируй ОДИН новый вопрос, который:
1. относится к текущему этапу
2. НЕ повторяет предыдущие
3. проверяет реальный опыт кандидата

Верни только текст вопроса.
"""

    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]

    q = hf_chat(messages, temperature=0.3, max_tokens=90).strip()

    return q


def score_candidate(vacancy_text: str, resume_text: str, answers: dict) -> str:
    """
    Скоринг ДОЛЖЕН ВИДЕТЬ ТОЛЬКО АДМИН (через админку).
    Поэтому тут просто возвращаем строку-отчет, а дальше кладем ее в payload.meta.
    """
    system = (
        "Ты помощник рекрутера. Оцени кандидата по ответам интервью. "
        "Верни строго в формате:\n"
        "Score: X/10\n"
        "Strengths:\n- ...\n- ...\n"
        "Risks:\n- ...\n- ...\n"
        "Recommendations:\n- ...\n"
        "Никаких лишних пояснений."
    )

    user = f"""
Вакансия:
{vacancy_text[:3000]}

Резюме:
{resume_text[:3000]}

Ответы кандидата (JSON):
{json.dumps(answers, ensure_ascii=False)[:7000]}

Сформируй итоговую оценку.
""".strip()

    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]

    return hf_chat(messages, temperature=0.2, max_tokens=260).strip()


# ---------- VK BOT ----------
vk_session = vk_api.VkApi(token=VK_TOKEN)
vk = vk_session.get_api()
longpoll = VkLongPoll(vk_session)

INTERVIEW_STEPS = [
    "Релевантность имеющегося опыта",
    "Описание конкретного кейса из опыта",
    "Взаимодействие с командой",
    "Опыт работы в конфликтных условиях",
    "Отношение к коротким дедлайнам",
    "Обоснование принятых решений",
]
MAX_Q = len(INTERVIEW_STEPS)

# user_states[user_id] = {"step": 0, "answers": {}, "last_q": ""}
user_states = {}


def send_message(user_id, text):
    vk.messages.send(user_id=user_id, message=text, random_id=0)


def ask_next_question(user_id, state):
    q = generate_question(
        vacancy_text=VACANCY_TEXT,
        resume_text=RESUME_TEXT,
        answers=state["answers"],
        step=state["step"],
    )
    state["last_q"] = q
    send_message(user_id, q)


print("VK bot started")
print(f"HF model: {HF_MODEL}")
print(f"Backend URL: {BACKEND_URL}")


for event in longpoll.listen():
    if event.type != VkEventType.MESSAGE_NEW or not event.to_me:
        continue

    user_id = event.user_id
    text = (event.text or "").strip()

    # команды
    if text.lower() in ["/start", "start", "начать"]:
        user_states[user_id] = {"step": 0, "answers": {}, "last_q": ""}
        send_message(user_id, "Начинаем интервью (6 вопросов). Отвечайте развернуто.")
        ask_next_question(user_id, user_states[user_id])
        continue

    if text.lower() in ["/stop", "stop", "стоп", "выход"]:
        user_states.pop(user_id, None)
        send_message(user_id, "Интервью остановлено.")
        continue

    # если интервью не начато
    if user_id not in user_states:
        send_message(user_id, "Напишите /start чтобы начать интервью.")
        continue

    state = user_states[user_id]

       # сохраняем ответ на текущий шаг
    step_idx = state["step"]
    if step_idx < MAX_Q:
        last_question = state.get("last_q", f"question_{step_idx + 1}")
        state["answers"][last_question] = text
        state["step"] += 1

    # если вопросы закончились — скорим и отправляем на backend
    if state["step"] >= MAX_Q:
        # кандидату — только финал без оценки
        send_message(user_id, "✅ Спасибо! Интервью завершено. Ответы отправлены на обработку.")

        # скоринг только для админа
        try:
            report = score_candidate(VACANCY_TEXT, RESUME_TEXT, state["answers"])
        except Exception as e:
            report = f"Scoring unavailable: {e}"
            print("Scoring error:", e)
        send_message(user_id, "📊 Результат интервью:\n\n" + report)
        payload = {
            "vk_user_id": user_id,
            "full_name": f"vk_user_{user_id}",
            "answers": state["answers"],
            "meta": {
                "llm_provider": "huggingface",
                "model": HF_MODEL,
                "llm_score_report": report,
                "vacancy_source": "data/vacancy.txt",
                "resume_source": "data/resume.txt",
            },
        }

        try:
            requests.post(BACKEND_URL, json=payload, timeout=30).raise_for_status()
        except Exception as e:
            print("Backend send error:", e)

        user_states.pop(user_id, None)
    else:
        ask_next_question(user_id, state)