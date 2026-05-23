import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import httpx

from app.schemas import BirthTimeRectifierRequest


DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _clean_text(text: str) -> str:
    return text.lstrip("\ufeff").strip()


def _skill_root_candidates() -> list[Path]:
    configured = os.environ.get("VEDIC_SKILL_PACK_PATH", "").strip()
    candidates: list[Path] = []

    if configured:
        candidates.append(Path(configured))

    project_root = _project_root()
    candidates.extend(
        [
            project_root / ".external" / "vedic-astro-skills" / "claude-code" / "skills",
            project_root / "skills" / "vedic-astro-skills" / "claude-code" / "skills",
        ]
    )
    return candidates


@lru_cache(maxsize=1)
def get_skill_root() -> Path | None:
    for candidate in _skill_root_candidates():
        if candidate.exists():
            return candidate
    return None


def _read_excerpt(path: Path, max_lines: int) -> str:
    lines = _clean_text(path.read_text(encoding="utf-8")).splitlines()
    return "\n".join(lines[:max_lines]).strip()


@lru_cache(maxsize=1)
def load_rectifier_guidance() -> tuple[str, list[dict[str, str]], Path | None]:
    root = get_skill_root()
    references: list[dict[str, str]] = []

    if root is None:
        return (
            "本地 vedic-rectifier skill 未找到。只能基于当前盘面和事件描述给出启发式时间校准建议，不能把不存在的精度说成已验证。",
            references,
            None,
        )

    excerpts: list[str] = []
    files = [
        ("vedic-rectifier/SKILL.md", 220),
        ("vedic-reader/resources/data_contract.md", 80),
    ]

    for relative_path, max_lines in files:
        absolute_path = root / relative_path
        if not absolute_path.exists():
            continue
        excerpts.append(f"## {relative_path}\n{_read_excerpt(absolute_path, max_lines)}")
        references.append(
            {
                "title": relative_path,
                "path": str(absolute_path),
                "type": "skill",
            }
        )

    guidance = "\n\n".join(excerpts).strip()
    if not guidance:
        guidance = "skill 目录已找到，但 rectifier 说明缺失。请保持保守，只输出建议时间区间和置信度，不伪装成已天文验证。"

    return guidance, references, root


def _fmt(value: Any, fallback: str = "未提供") -> str:
    if value is None:
        return fallback
    if isinstance(value, str):
        return value.strip() or fallback
    return str(value)


def _build_chart_snapshot(chart_payload: dict[str, Any], location_name: str) -> str:
    profile = chart_payload.get("profile", {})
    chart = chart_payload.get("chart", {})
    panchanga = chart_payload.get("panchanga", {})
    dasha = chart_payload.get("dasha", {})

    return "\n".join(
        [
            f"- 出生地点: {_fmt(location_name)}",
            f"- 当前录入出生日期: {_fmt(profile.get('birth_date'))}",
            f"- 当前录入出生时间: {_fmt(profile.get('birth_time'))}",
            f"- 纬度: {_fmt(profile.get('latitude'))}",
            f"- 经度: {_fmt(profile.get('longitude'))}",
            f"- 时区: UTC{_fmt(profile.get('timezone_offset'))}",
            f"- 上升: {_fmt(chart.get('lagna_sign'))}",
            f"- 月亮: {_fmt(chart.get('moon_sign'))}",
            f"- 太阳: {_fmt(chart.get('sun_sign'))}",
            f"- Nakshatra: {_fmt(panchanga.get('nakshatra'))}",
            f"- 当前大运: {_fmt(dasha.get('current'))}",
        ]
    )


def _build_event_block(payload: BirthTimeRectifierRequest) -> str:
    lines: list[str] = []

    for index, event in enumerate(payload.life_events, start=1):
        lines.append(
            f"{index}. 事件标题: {event.title}\n   时间提示: {event.date_hint or '未提供'}\n   事件描述: {event.description}"
        )

    return "\n".join(lines)


def _normalize_rectifier_payload(raw_text: str) -> dict[str, Any]:
    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError:
        return {
            "suggested_time": "",
            "time_range": "",
            "confidence": "low",
            "summary": raw_text.strip(),
            "rationale": [],
            "next_steps": [],
        }

    if not isinstance(parsed, dict):
        return {
            "suggested_time": "",
            "time_range": "",
            "confidence": "low",
            "summary": raw_text.strip(),
            "rationale": [],
            "next_steps": [],
        }

    rationale = parsed.get("rationale")
    next_steps = parsed.get("next_steps")

    return {
        "suggested_time": _fmt(parsed.get("suggested_time"), ""),
        "time_range": _fmt(parsed.get("time_range"), ""),
        "confidence": _fmt(parsed.get("confidence"), "low"),
        "summary": _fmt(parsed.get("summary"), raw_text.strip()),
        "rationale": rationale if isinstance(rationale, list) else [],
        "next_steps": next_steps if isinstance(next_steps, list) else [],
    }


def _build_messages(payload: BirthTimeRectifierRequest, guidance: str) -> list[dict[str, str]]:
    system_prompt = (
        "你是一位面向中文用户的印度占星出生时间校准助手。\n"
        "你必须严格基于当前盘面快照和用户提供的人生事件来做校准建议。\n"
        "不要编造额外的事件、宫位、相位或已经验证过的天文扫描结果。\n"
        "如果证据不足，必须坦率表达不确定性。\n"
        "输出必须是 JSON 对象，包含以下键："
        'suggested_time, time_range, confidence, summary, rationale, next_steps。\n'
        "其中 confidence 只能写 low / medium / high。\n"
        "rationale 和 next_steps 都必须是字符串数组。\n"
        "summary 用中文，2-4 句。\n\n"
        f"# 本地 rectifier 说明\n{guidance}"
    )

    user_prompt = (
        "请根据以下当前盘面和人生事件，对出生时间做一次 AI 校准建议。\n\n"
        f"# 当前盘面快照\n{_build_chart_snapshot(payload.chart, payload.location_name)}\n\n"
        f"# 人生事件\n{_build_event_block(payload)}\n\n"
        "要求：\n"
        "1. 尽量给出一个建议时间（HH:MM，本地时间）和一个建议时间区间。\n"
        "2. 如果证据不足，可以保留当前时间附近的区间，但要解释原因。\n"
        "3. 结论不能装作已经完成专业软件分钟级扫描；如果只是启发式建议，要明说。\n"
        "4. next_steps 里给出 2-4 条后续验证建议。"
    )

    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]


def _build_local_fallback(payload: BirthTimeRectifierRequest, reason: str) -> dict[str, Any]:
    current_time = _fmt(payload.chart.get("profile", {}).get("birth_time"), "")
    event_count = len(payload.life_events)
    summary = (
        f"当前先基于 {event_count} 个事件做本地兜底提示。"
        f" 你现在录入的出生时间是 {current_time or '未提供'}，但没有启用在线校准模型，"
        "所以还不能可靠地反推到更具体的分钟。"
    )

    return {
        "suggested_time": current_time,
        "time_range": "建议先补充到 5 个重大事件后再校准",
        "confidence": "low",
        "summary": summary,
        "rationale": [
            "出生时间校准需要更多事件锚点，至少覆盖学业、迁移、关系、职业或健康中的几类变化。",
            "当前兜底模式不会假装已经完成精确扫描，所以只给出流程建议。",
        ],
        "next_steps": [
            "补充 3 到 5 个带时间提示的人生事件。",
            "优先填写会明显改变生活轨迹的节点，例如搬家、升学、结婚、分手、转行或重大健康事件。",
            "补齐后重新运行 AI 校时，再用新的时间重看整体、事业和感情解读。",
        ],
        "model": "local-rectifier-fallback",
        "skill_bundle": {
            "name": "vedic-rectifier",
            "path": str(get_skill_root()) if get_skill_root() else "",
            "mode": "local-fallback",
        },
        "references": [],
        "warning": reason,
    }


async def generate_birth_time_rectification(
    payload: BirthTimeRectifierRequest,
) -> dict[str, Any]:
    guidance, references, root = load_rectifier_guidance()
    api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    model = os.environ.get("DEEPSEEK_MODEL", "deepseek-v4-flash").strip() or "deepseek-v4-flash"

    if not api_key:
        return _build_local_fallback(payload, "未配置 DeepSeek API Key")

    request_body = {
        "model": model,
        "temperature": 0.3,
        "max_tokens": 1400,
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
        return _build_local_fallback(payload, f"DeepSeek 接口返回 {exc.response.status_code}")
    except httpx.HTTPError:
        return _build_local_fallback(payload, "DeepSeek 请求失败")

    payload_json = response.json()
    raw_text = payload_json["choices"][0]["message"]["content"].strip()
    normalized = _normalize_rectifier_payload(raw_text)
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
