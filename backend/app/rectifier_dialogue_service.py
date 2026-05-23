import json
import os
from typing import Any

import httpx

from app.birth_time_rectifier_service import (
    DEEPSEEK_API_URL,
    _build_chart_snapshot,
    _build_local_fallback,
    _clean_text,
    _fmt,
    load_rectifier_guidance,
)
from app.schemas import BirthTimeRectifierDialogueRequest, BirthTimeRectifierRequest


def _build_event_block(events: list[dict[str, str]]) -> str:
    if not events:
        return "暂无已确认事件。"

    lines: list[str] = []
    for index, event in enumerate(events, start=1):
        lines.append(
            f"{index}. 事件标题: {_fmt(event.get('title'))}\n"
            f"   时间提示: {_fmt(event.get('date_hint'))}\n"
            f"   事件描述: {_fmt(event.get('description'))}"
        )
    return "\n".join(lines)


def _build_dialogue_block(messages: list[dict[str, str]]) -> str:
    if not messages:
        return "暂无历史对话。"

    return "\n".join(
        f"{'AI' if message.get('role') == 'assistant' else '用户'}: {_fmt(message.get('content'), '')}"
        for message in messages
    )


def _normalize_events(raw_events: Any) -> list[dict[str, str]]:
    if not isinstance(raw_events, list):
        return []

    normalized: list[dict[str, str]] = []
    for item in raw_events:
        if not isinstance(item, dict):
            continue
        title = _fmt(item.get("title"), "")
        description = _fmt(item.get("description"), "")
        if not title or not description:
            continue
        normalized.append(
            {
                "title": title[:80],
                "date_hint": _fmt(item.get("date_hint"), "")[:40],
                "description": description[:240],
            }
        )
    return normalized


def _normalize_dialogue_payload(raw_text: str) -> dict[str, Any]:
    fallback = {
        "assistant_message": "我先记下你刚刚说的内容。为了更准确地反推出生时间，请继续补充下一个真正改变生活轨迹的事件，尽量带上年份或月份。",
        "should_continue": True,
        "confidence": "low",
        "suggested_time": "",
        "time_range": "",
        "summary": raw_text.strip(),
        "rationale": [],
        "next_steps": [],
        "events": [],
    }

    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError:
        return fallback

    if not isinstance(parsed, dict):
        return fallback

    return {
        "assistant_message": _fmt(parsed.get("assistant_message"), fallback["assistant_message"]),
        "should_continue": bool(parsed.get("should_continue", True)),
        "confidence": _fmt(parsed.get("confidence"), "low"),
        "suggested_time": _fmt(parsed.get("suggested_time"), ""),
        "time_range": _fmt(parsed.get("time_range"), ""),
        "summary": _fmt(parsed.get("summary"), ""),
        "rationale": parsed.get("rationale") if isinstance(parsed.get("rationale"), list) else [],
        "next_steps": parsed.get("next_steps") if isinstance(parsed.get("next_steps"), list) else [],
        "events": _normalize_events(parsed.get("events")),
    }


def _build_messages(payload: BirthTimeRectifierDialogueRequest, guidance: str) -> list[dict[str, str]]:
    system_prompt = (
        "你是 Chronos Architect，一位面向中文用户的吠陀占星出生时间校准助手。\n"
        "你必须遵循本地 vedic-rectifier skill 的方法：先收集重大人生事件，再根据盘面、事件和大运逻辑做出生时间逆推。\n"
        "你现在的任务是进行多轮对话，不是一次性结束。\n"
        "如果信息不足，就继续追问，直到你认为已经可以给出相对明确的出生时间建议。\n"
        "不要固定只问三题；问题数量由证据充分程度决定。\n"
        "每轮最多只问一个最有价值的问题，问题要具体、像真人访谈。\n"
        "当你已经足够有把握时，should_continue 必须返回 false，并给出 suggested_time、time_range、summary、rationale、next_steps。\n"
        "当你还不够确定时，should_continue 返回 true，suggested_time 和 time_range 可以留空。\n"
        "输出必须严格是 JSON 对象，包含这些键："
        "assistant_message, should_continue, confidence, suggested_time, time_range, summary, rationale, next_steps, events。\n"
        "confidence 只能是 low / medium / high。\n"
        "events 必须是数组，每项包含 title, date_hint, description。\n"
        "你可以对已有事件做整理、合并和改写，但不能编造用户没说过的事实。\n"
        "assistant_message 里不要出现 Markdown 星号，不要输出代码块。\n\n"
        f"# 本地 rectifier 说明\n{guidance}"
    )

    user_prompt = (
        "请基于以下盘面快照、已确认事件和历史对话，决定下一步是继续追问，还是给出最终校时结论。\n\n"
        f"# 当前盘面快照\n{_build_chart_snapshot(payload.chart, payload.location_name)}\n\n"
        f"# 已确认事件\n{_build_event_block([event.model_dump() for event in payload.extracted_events])}\n\n"
        f"# 历史对话\n{_build_dialogue_block([message.model_dump() for message in payload.messages])}\n\n"
        "要求：\n"
        "1. 如果用户刚刚提供了新事实，请先把它整理进 events。\n"
        "2. 如果线索还不够，就继续问最关键的下一问，而不是泛泛地让用户多说一点。\n"
        "3. 如果你已经能给出时间建议，结论必须明确说明这是启发式推断还是相对高置信判断。\n"
        "4. 问题尽量围绕迁移、升学、职业、关系、健康、父母家庭冲击、重大财务波动这些高区分度事件。"
    )

    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]


def _build_local_dialogue_fallback(
    payload: BirthTimeRectifierDialogueRequest, reason: str
) -> dict[str, Any]:
    events = [event.model_dump() for event in payload.extracted_events]
    if len(events) >= 4:
        final = _build_local_fallback(
            BirthTimeRectifierRequest(
                location_name=payload.location_name,
                chart=payload.chart,
                life_events=payload.extracted_events[:5],
            ),
            reason,
        )
        final.update(
            {
                "assistant_message": "我先根据当前事件做了一次保守校时结论。如果你还想继续缩小分钟范围，可以再补一两个高冲击事件。",
                "should_continue": False,
                "events": events,
            }
        )
        return final

    return {
        "assistant_message": "我已经记下你刚才的内容了。为了继续反推出生时间，请再说一个影响特别大的事件，最好带上年份或月份，比如搬家、升学、分手、重病、转行、亲人变故这一类。",
        "should_continue": True,
        "confidence": "low",
        "suggested_time": "",
        "time_range": "",
        "summary": "",
        "rationale": [],
        "next_steps": [],
        "events": events,
        "model": "local-rectifier-dialogue-fallback",
        "skill_bundle": {
            "name": "vedic-rectifier",
            "path": "",
            "mode": "local-fallback",
        },
        "references": [],
        "warning": reason,
    }


async def generate_birth_time_rectifier_dialogue(
    payload: BirthTimeRectifierDialogueRequest,
) -> dict[str, Any]:
    guidance, references, root = load_rectifier_guidance()
    api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    model = os.environ.get("DEEPSEEK_MODEL", "deepseek-v4-flash").strip() or "deepseek-v4-flash"

    if not api_key:
        return _build_local_dialogue_fallback(payload, "未配置 DeepSeek API Key")

    request_body = {
        "model": model,
        "temperature": 0.35,
        "max_tokens": 1800,
        "messages": _build_messages(payload, guidance),
    }

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                DEEPSEEK_API_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=request_body,
            )
            response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        return _build_local_dialogue_fallback(payload, f"DeepSeek 接口返回 {exc.response.status_code}")
    except httpx.HTTPError:
        return _build_local_dialogue_fallback(payload, "DeepSeek 请求失败")

    payload_json = response.json()
    raw_text = _clean_text(payload_json["choices"][0]["message"]["content"])
    normalized = _normalize_dialogue_payload(raw_text)
    if not normalized["events"]:
        normalized["events"] = [event.model_dump() for event in payload.extracted_events]
    normalized.update(
        {
            "model": payload_json.get("model", model),
            "skill_bundle": {
                "name": "vedic-rectifier",
                "path": str(root) if root else "",
                "mode": "deepseek",
            },
            "references": references,
        }
    )
    return normalized
