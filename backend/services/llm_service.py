from __future__ import annotations

import json
import os
import re
from typing import Any

from openai import OpenAI


class LLMService:
    def __init__(self) -> None:
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.client = OpenAI(api_key=self.api_key) if self.api_key else None

    def analyze_change(
        self,
        *,
        old_text: str,
        new_text: str,
        laws: list[dict[str, Any]],
    ) -> dict[str, Any]:
        if self.client is None:
            return self._fallback_analysis(old_text=old_text, new_text=new_text, laws=laws)

        prompt = self._build_prompt(old_text=old_text, new_text=new_text, laws=laws)
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                temperature=0.1,
                response_format={"type": "json_object"},
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Ты AI-ассистент для юридического анализа изменений нормативных актов. "
                            "Отвечай строго валидным JSON."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
            )
            raw_content = response.choices[0].message.content or "{}"
            parsed = json.loads(raw_content)
            return self._normalize_result(parsed, laws)
        except Exception:
            return self._fallback_analysis(old_text=old_text, new_text=new_text, laws=laws)

    def _build_prompt(self, *, old_text: str, new_text: str, laws: list[dict[str, Any]]) -> str:
        return f"""
Проанализируй изменение:

Было:
{old_text or "Нет текста"}

Стало:
{new_text or "Текст удален"}

И статьи закона:
{json.dumps(laws, ensure_ascii=False, indent=2)}

Ответь JSON:
{{
  "conflict": true/false,
  "risk": "green|yellow|red",
  "law_article": "строка",
  "explanation": "краткое объяснение"
}}
""".strip()

    def _normalize_result(self, payload: dict[str, Any], laws: list[dict[str, Any]]) -> dict[str, Any]:
        risk = str(payload.get("risk", "yellow")).lower()
        if risk not in {"green", "yellow", "red"}:
            risk = "yellow"

        law_matches = laws[0]["law_matches"] if laws else []
        best_match = law_matches[0] if law_matches else {}

        return {
            "conflict": bool(payload.get("conflict", False)),
            "risk": risk,
            "law_article": payload.get("law_article") or self._format_law_article(best_match),
            "explanation": payload.get("explanation") or "LLM не вернул объяснение.",
        }

    def _fallback_analysis(self, *, old_text: str, new_text: str, laws: list[dict[str, Any]]) -> dict[str, Any]:
        combined = f"{old_text}\n{new_text}".lower()
        law_matches = laws[0]["law_matches"] if laws else []
        best_match = law_matches[0] if law_matches else {}
        best_text = best_match.get("text", "").lower()

        red_triggers = [
            ("45 календарных дней", "30"),
            ("без получения отдельного согласия", "соглас"),
            ("простой электронной подписью", "квалифицирован"),
            ("без обязательных требований по защите", "защит"),
            ("в любой внутренней системе", "защит"),
        ]
        yellow_triggers = ["может", "допускается", "подрядчикам", "любой", "не менее"]

        risk = "green"
        conflict = False
        explanation = "Явных противоречий с найденными нормами не обнаружено."

        for phrase, law_hint in red_triggers:
            if phrase in combined and law_hint in best_text:
                risk = "red"
                conflict = True
                explanation = (
                    "Изменение выглядит как прямое отступление от найденной нормы закона "
                    f"«{best_match.get('law_name', 'НПА')}»."
                )
                break

        if risk == "green" and any(trigger in combined for trigger in yellow_triggers):
            risk = "yellow"
            conflict = bool(best_match)
            explanation = (
                "Изменение затрагивает чувствительную формулировку и требует ручной юридической проверки."
            )

        if best_match and risk == "green" and self._has_keyword_overlap(new_text or old_text, best_text):
            risk = "yellow"
            explanation = "Найдены пересечения с нормой закона, но прямой конфликт неочевиден."

        return {
            "conflict": conflict,
            "risk": risk,
            "law_article": self._format_law_article(best_match),
            "explanation": explanation,
        }

    def _has_keyword_overlap(self, text: str, law_text: str) -> bool:
        source_words = set(re.findall(r"\w+", text.lower(), re.UNICODE))
        law_words = set(re.findall(r"\w+", law_text.lower(), re.UNICODE))
        return len(source_words & law_words) >= 4

    def _format_law_article(self, match: dict[str, Any]) -> str:
        if not match:
            return ""
        return f"{match.get('law_name', '')}, {match.get('article', '')}".strip(", ")

