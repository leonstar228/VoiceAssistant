from dataclasses import replace
import json
import logging

from google import genai

from service.commands import COMMANDS, Reply, execute, local_reply


DEFAULT_MODEL = "gemini-3.5-flash-lite"
INSTRUCTION = """Ти голосовий асистент Windows. Відповідай українською, одним коротким
реченням без розмітки. Для чіткого запиту на дію виклич рівно одну відповідну функцію.
Назва програми сама по собі означає запит на відкриття. Не виконуй заперечення.
Якщо запит неоднозначний, містить кілька дій чи дія недоступна, попроси уточнення.
Не стверджуй, що дія виконана, без результату функції. Після отримання результату
озвуч його зміст, врахуй помилки та більше не викликай функцій."""

TOOLS = [
    {
        "type": "function",
        "name": name,
        "description": command.description,
        "parameters": {"type": "object", "properties": {}},
    }
    for name, command in COMMANDS.items()
]


class Agent:
    def __init__(self, key: str = "", model: str = DEFAULT_MODEL):
        self.client = genai.Client(api_key=key) if key else None
        self.model = model

    def _request(self, history: list):
        try:
            return self.client.interactions.create(
                model=self.model, system_instruction=INSTRUCTION, tools=TOOLS,
                input=history, store=False, timeout=15,
            )
        except Exception as error:
            # Повний текст помилки SDK може містити дані запиту.
            logging.warning("Gemini: %s", type(error).__name__)
            return None

    def respond(self, text: str) -> Reply:
        if not self.client:
            return local_reply(text)

        history = [{"type": "user_input", "content": [{"type": "text", "text": text}]}]
        first = self._request(history)
        if first is None:
            return replace(local_reply(text), notice="Gemini недоступний. Локальний режим.")

        calls = [step for step in first.steps or [] if step.type == "function_call"]
        if not calls:
            return Reply(first.output_text or "Уточніть команду, будь ласка.")
        if len(calls) != 1:
            return Reply("Скажіть одну команду за раз.", ok=False)
        call = calls[0]
        if call.name not in COMMANDS or call.arguments not in ({}, None):
            return Reply("Ця дія недоступна.", ok=False)

        result = execute(call.name)
        # Після виконання не запускаємо команду повторно навіть у разі збою API.
        history = history + [step.model_dump(exclude_none=True) for step in first.steps]
        history.append({
            "type": "function_result",
            "call_id": call.id,
            "name": call.name,
            "result": [{"type": "text", "text": json.dumps(
                {"ok": result.ok, "message": result.text}, ensure_ascii=False
            )}],
        })
        final = self._request(history)
        if final is None:
            return replace(result, notice="Gemini недоступний. Озвучую результат команди.")
        if not result.ok or not final.output_text:
            return result
        return replace(result, text=final.output_text.strip() or result.text)
