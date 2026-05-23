import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import httpx

from app.schemas import ChartReadingRequest


DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"

DEFAULT_QUESTIONS = {
    "core": "请基于这张印度星盘做一份整体解读，重点说明核心性格、优势、风险和下一步观察重点。",
    "career": "请基于这张印度星盘做一份事业解读，重点说明职业结构、适合的方向、当前阶段和行动建议。",
    "love": "请基于这张印度星盘做一份感情解读，重点说明关系模式、伴侣主题、当前窗口和行动建议。",
}

SKILL_CONFIG = {
    "core": {
        "name": "vedic-core",
        "label": "整体解读",
        "files": [
            ("vedic-core/SKILL.md", 180),
            ("vedic-reader/resources/data_contract.md", 120),
        ],
    },
    "career": {
        "name": "vedic-career",
        "label": "事业解读",
        "files": [
            ("vedic-career/SKILL.md", 160),
            ("vedic-core/SKILL.md", 100),
        ],
    },
    "love": {
        "name": "vedic-love",
        "label": "感情解读",
        "files": [
            ("vedic-love/SKILL.md", 160),
            ("vedic-core/SKILL.md", 100),
        ],
    },
}


@dataclass(frozen=True)
class SkillBundle:
    focus: str
    name: str
    label: str
    guidance: str
    references: list[dict[str, str]]
    root: Path | None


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


@lru_cache(maxsize=8)
def load_skill_bundle(focus: str) -> SkillBundle:
    config = SKILL_CONFIG[focus]
    root = get_skill_root()
    references: list[dict[str, str]] = []

    if root is None:
        return SkillBundle(
            focus=focus,
            name=config["name"],
            label=config["label"],
            guidance=(
                "本地 vedic-astro-skills 未找到。请保持审慎原则，只根据提供的星盘事实输出中文解读，"
                "不要编造不存在的行星、宫位、相位或分盘结论。"
            ),
            references=references,
            root=None,
        )

    excerpts: list[str] = []
    for relative_path, max_lines in config["files"]:
        absolute_path = root / relative_path
        if not absolute_path.exists():
            continue
        excerpts.append(f"## 本地技能文件: {relative_path}\n{_read_excerpt(absolute_path, max_lines)}")
        references.append(
            {
                "title": relative_path,
                "path": str(absolute_path),
                "type": "skill",
            }
        )

    guidance = "\n\n".join(excerpts).strip()
    if not guidance:
        guidance = (
            "本地技能包已定位，但关键说明文件缺失。请保持审慎和反确认偏误原则，"
            "只根据提供的星盘事实输出中文解读。"
        )

    return SkillBundle(
        focus=focus,
        name=config["name"],
        label=config["label"],
        guidance=guidance,
        references=references,
        root=root,
    )


def _fmt(value: Any, fallback: str = "未识别") -> str:
    if value is None:
        return fallback
    if isinstance(value, str):
        return value.strip() or fallback
    return str(value)


def _number(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.2f}"
    if isinstance(value, int):
        return str(value)
    return _fmt(value)


def _find_house(chart_payload: dict[str, Any], house_number: int) -> dict[str, Any] | None:
    houses = chart_payload.get("chart", {}).get("houses", [])
    if not isinstance(houses, list):
        return None
    for house in houses:
        if isinstance(house, dict) and house.get("house") == house_number:
            return house
    return None


def _find_divisional_chart(chart_payload: dict[str, Any], chart_key: str) -> dict[str, Any] | None:
    divisional = chart_payload.get("chart", {}).get("divisional_charts", [])
    if not isinstance(divisional, list):
        return None
    for item in divisional:
        if isinstance(item, dict) and item.get("chart_key") == chart_key:
            return item
    return None


def _build_chart_facts(chart_payload: dict[str, Any], location_name: str) -> str:
    profile = chart_payload.get("profile", {})
    chart = chart_payload.get("chart", {})
    panchanga = chart_payload.get("panchanga", {})
    dasha = chart_payload.get("dasha", {})
    meta = chart_payload.get("meta", {})
    houses = chart.get("houses", [])
    planets = chart.get("planets", [])
    divisional = chart.get("divisional_charts", [])

    lines = [
        "# 基础档案",
        f"- 姓名: {_fmt(profile.get('name'), '访客')}",
        f"- 出生日期: {_fmt(profile.get('birth_date'))}",
        f"- 出生时间: {_fmt(profile.get('birth_time'))}",
        f"- 出生地点: {_fmt(location_name, '未提供')}",
        f"- 纬度: {_number(profile.get('latitude'))}",
        f"- 经度: {_number(profile.get('longitude'))}",
        f"- 时区: UTC{profile.get('timezone_offset', '')}",
        "",
        "# 核心摘要",
        f"- 上升星座: {_fmt(chart.get('lagna_sign'))}",
        f"- 月亮星座: {_fmt(chart.get('moon_sign'))}",
        f"- 太阳星座: {_fmt(chart.get('sun_sign'))}",
        f"- Nakshatra: {_fmt(panchanga.get('nakshatra'))}",
        f"- Tithi: {_fmt(panchanga.get('tithi'))}",
        f"- 当前大运: {_fmt(dasha.get('current'))}",
        f"- 排盘引擎: {_fmt(meta.get('engine'))}",
        f"- Ayanamsa: {_fmt(meta.get('ayanamsa'))}",
        "",
        "# 十二宫位",
    ]

    if isinstance(houses, list):
        for house in houses:
            if not isinstance(house, dict):
                continue
            occupants = house.get("occupants", [])
            occupants_text = "、".join(str(item) for item in occupants) if occupants else "无"
            lines.append(
                (
                    f"- 第{_fmt(house.get('house'))}宫: 星座={_fmt(house.get('sign'))}; "
                    f"宫主={_fmt(house.get('lord'))}; 宫主落点={_fmt(house.get('lord_placed_sign'))}"
                    f"/第{_fmt(house.get('lord_placed_house'))}宫; "
                    f"宫头度数={_number(house.get('sign_degrees'))}; "
                    f"Nakshatra={_fmt(house.get('nakshatra'))}; Pada={_fmt(house.get('pada'))}; "
                    f"月宿主神={_fmt(house.get('nakshatra_deity'))}; "
                    f"落入行星={occupants_text}; Bhava Bala={_number(house.get('bhava_bala'))}"
                )
            )

    lines.extend(["", "# 九大行星"])
    if isinstance(planets, list):
        for planet in planets:
            if not isinstance(planet, dict):
                continue
            houses_text = ",".join(str(item) for item in planet.get("lordship_houses", [])) or "无"
            lines.append(
                (
                    f"- {_fmt(planet.get('planet'))}: 第{_fmt(planet.get('house'))}宫, {_fmt(planet.get('sign'))}, "
                    f"度数={_number(planet.get('degrees'))}, Nakshatra={_fmt(planet.get('nakshatra'))}, "
                    f"Pada={_fmt(planet.get('pada'))}, 月宿主神={_fmt(planet.get('nakshatra_deity'))}, "
                    f"运动={_fmt(planet.get('motion_type'))}, Dignity={_fmt(planet.get('dignity'))}, "
                    f"主宰宫位={houses_text}, 合相={','.join(str(item) for item in planet.get('conjuncts', [])) or '无'}, "
                    f"Shadbala={_number(planet.get('shadbala_total'))}/{_number(planet.get('shadbala_min_required'))}"
                )
            )

    lines.extend(["", "# 分盘与阶段"])
    if isinstance(divisional, list) and divisional:
        for item in divisional:
            if not isinstance(item, dict):
                continue
            lines.append(
                (
                    f"- {_fmt(item.get('label'))}: Asc={_fmt(item.get('ascendant_sign'))}, "
                    f"源自第{_fmt(item.get('source_house'))}宫, 主题={_fmt(item.get('focus'))}"
                )
            )
    else:
        lines.append("- 暂无可用分盘摘要")

    tenth_house = _find_house(chart_payload, 10)
    seventh_house = _find_house(chart_payload, 7)
    d9_chart = _find_divisional_chart(chart_payload, "d9")
    d10_chart = _find_divisional_chart(chart_payload, "d10")

    lines.extend(
        [
            "",
            "# 重点观察位",
            f"- 第10宫: {_fmt(tenth_house.get('sign') if tenth_house else None)}",
            f"- 第7宫: {_fmt(seventh_house.get('sign') if seventh_house else None)}",
            f"- D9分盘Asc: {_fmt(d9_chart.get('ascendant_sign') if d9_chart else None)}",
            f"- D10分盘Asc: {_fmt(d10_chart.get('ascendant_sign') if d10_chart else None)}",
        ]
    )

    return "\n".join(lines)


def _build_messages(payload: ChartReadingRequest, bundle: SkillBundle) -> list[dict[str, str]]:
    question = payload.question.strip() or DEFAULT_QUESTIONS[payload.focus]
    chart_facts = _build_chart_facts(payload.chart, payload.location_name)

    system_prompt = (
        "你是一个面向中文用户的印度占星解读助手。"
        "你必须严格遵守本地技能包里的审慎、反确认偏误、语言风格和输出规则。"
        "你只能依据用户提供的星盘事实做推断，不能编造没有给出的行星、宫位、相位、分盘或人生经历。"
        "如果数据不足，必须明确说明不确定性。"
        "回答使用中文 Markdown，优先结构为：核心判断 / 为什么 / 建议。"
        "如果是事业或感情焦点，要优先围绕该主题，但仍然要从整张盘出发。"
        "\n\n# 本地技能包摘要\n"
        f"{bundle.guidance}"
    )

    user_prompt = (
        f"当前任务焦点: {bundle.label}\n"
        f"用户问题: {question}\n\n"
        "请基于以下结构化星盘事实进行解读：\n"
        f"{chart_facts}\n\n"
        "输出要求：\n"
        "1. 先给一个短的结论段。\n"
        "2. 再给 3-5 条证据与逻辑，每条都要引用上面的盘面事实。\n"
        "3. 最后给 2-3 条务实建议。\n"
        "4. 不要假装你看到了未提供的原始截图、PDF 或用户传记。"
    )

    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]


def _build_local_fallback(payload: ChartReadingRequest, bundle: SkillBundle, reason: str) -> str:
    chart = payload.chart.get("chart", {})
    panchanga = payload.chart.get("panchanga", {})
    dasha = payload.chart.get("dasha", {})
    tenth_house = _find_house(payload.chart, 10)
    seventh_house = _find_house(payload.chart, 7)
    d9_chart = _find_divisional_chart(payload.chart, "d9")
    d10_chart = _find_divisional_chart(payload.chart, "d10")

    answer_parts = [
        f"这是本地兜底模式下的{bundle.label}摘要。",
        (
            f"这张盘当前最先要看的核心标签是：上升 {_fmt(chart.get('lagna_sign'))}、"
            f"月亮 {_fmt(chart.get('moon_sign'))}、太阳 {_fmt(chart.get('sun_sign'))}、"
            f"Nakshatra {_fmt(panchanga.get('nakshatra'))}。"
        ),
        (
            f"时间层上，目前显示的大运阶段是 {_fmt(dasha.get('current'))}，"
            "所以所有判断都要带着“当前节奏”去看，而不是只看静态结构。"
        ),
    ]

    if payload.focus == "career":
        answer_parts.append(
            (
                f"事业先看第10宫与 D10。当前第10宫落在 {_fmt(tenth_house.get('sign') if tenth_house else None)}，"
                f"D10 上升是 {_fmt(d10_chart.get('ascendant_sign') if d10_chart else None)}。"
                "这更适合先判断职业角色和社会呈现方式，再细看具体岗位。"
            )
        )
    elif payload.focus == "love":
        answer_parts.append(
            (
                f"感情先看第7宫与 D9。当前第7宫落在 {_fmt(seventh_house.get('sign') if seventh_house else None)}，"
                f"D9 上升是 {_fmt(d9_chart.get('ascendant_sign') if d9_chart else None)}。"
                "这更适合先判断关系模式和承诺方式，再谈具体时间窗口。"
            )
        )
    else:
        answer_parts.append(
            "整体解读建议先把静态结构和时间节奏拆开看：先看上升、月亮、太阳定义底色，再用 Panchanga 与 Dasha 判断当前更容易落地的主题。"
        )

    answer_parts.append(f"说明：当前已切换为本地解读兜底，因为 {reason}。")
    return "\n\n".join(answer_parts)


async def _call_deepseek(payload: ChartReadingRequest, bundle: SkillBundle, api_key: str, model: str) -> dict[str, Any]:
    request_body = {
        "model": model,
        "temperature": 0.4,
        "max_tokens": 1400,
        "messages": _build_messages(payload, bundle),
    }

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

    payload_json = response.json()
    answer = payload_json["choices"][0]["message"]["content"].strip()
    return {
        "answer": answer,
        "model": payload_json.get("model", model),
        "focus": payload.focus,
        "skill_bundle": {
            "name": bundle.name,
            "path": str(bundle.root) if bundle.root else "",
            "mode": "deepseek",
        },
        "references": bundle.references,
    }


async def generate_chart_reading(payload: ChartReadingRequest) -> dict[str, Any]:
    bundle = load_skill_bundle(payload.focus)
    api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    model = os.environ.get("DEEPSEEK_MODEL", "deepseek-v4-flash").strip() or "deepseek-v4-flash"

    if not api_key:
        return {
            "answer": _build_local_fallback(payload, bundle, reason="未配置 DeepSeek API Key"),
            "model": "local-chart-reading-fallback",
            "focus": payload.focus,
            "skill_bundle": {
                "name": bundle.name,
                "path": str(bundle.root) if bundle.root else "",
                "mode": "local-fallback",
            },
            "references": bundle.references,
        }

    try:
        return await _call_deepseek(payload, bundle, api_key, model)
    except httpx.HTTPStatusError as exc:
        reason = f"DeepSeek 接口返回 {exc.response.status_code}"
    except httpx.HTTPError:
        reason = "DeepSeek 请求失败"

    return {
        "answer": _build_local_fallback(payload, bundle, reason=reason),
        "model": "local-chart-reading-fallback",
        "focus": payload.focus,
        "skill_bundle": {
            "name": bundle.name,
            "path": str(bundle.root) if bundle.root else "",
            "mode": "local-fallback",
        },
        "references": bundle.references,
    }
