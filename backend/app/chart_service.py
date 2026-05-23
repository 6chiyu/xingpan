from datetime import datetime
from math import floor
from typing import Any

from app.schemas import BirthChartRequest


SIGNS = [
    "白羊座",
    "金牛座",
    "双子座",
    "巨蟹座",
    "狮子座",
    "处女座",
    "天秤座",
    "天蝎座",
    "射手座",
    "摩羯座",
    "水瓶座",
    "双鱼座",
]

PLANET_ORDER = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]

DIVISIONAL_CHART_LABELS = {
    "d1": "本命盘",
    "d7": "Saptamsa 子女/延续主题",
    "d9": "Navamsa 婚姻与成熟结构",
    "d10": "Dasamsa 事业与社会角色",
}

NAKSHATRAS = [
    "Ashwini",
    "Bharani",
    "Krittika",
    "Rohini",
    "Mrigashira",
    "Ardra",
    "Punarvasu",
    "Pushya",
    "Ashlesha",
    "Magha",
    "Purva Phalguni",
    "Uttara Phalguni",
    "Hasta",
    "Chitra",
    "Swati",
    "Vishakha",
    "Anuradha",
    "Jyeshtha",
    "Mula",
    "Purva Ashadha",
    "Uttara Ashadha",
    "Shravana",
    "Dhanishta",
    "Shatabhisha",
    "Purva Bhadrapada",
    "Uttara Bhadrapada",
    "Revati",
]


def calculate_birth_chart(payload: BirthChartRequest) -> dict[str, Any]:
    birth_dt = datetime.combine(payload.birth_date, payload.birth_time)

    try:
        return _calculate_with_jyotishganit(payload, birth_dt)
    except Exception as exc:
        return _calculate_fallback(payload, birth_dt, str(exc))


def _calculate_with_jyotishganit(payload: BirthChartRequest, birth_dt: datetime) -> dict[str, Any]:
    from jyotishganit import calculate_birth_chart as calculate_engine_chart
    from jyotishganit import get_birth_chart_json

    chart = calculate_engine_chart(
        birth_date=birth_dt,
        latitude=payload.latitude,
        longitude=payload.longitude,
        timezone_offset=payload.timezone_offset,
        name=payload.name,
    )
    raw_chart = get_birth_chart_json(chart)
    houses = _extract_houses(raw_chart)
    planets = _extract_planets(raw_chart, houses)
    panchanga = _extract_panchanga(raw_chart)
    dasha = _extract_dasha(raw_chart)
    divisional_charts = _extract_divisional_charts(raw_chart)
    ayanamsa = _extract_ayanamsa(raw_chart)

    return {
        "profile": _profile(payload),
        "requirements": _requirements_payload(),
        "chart": {
            "lagna_sign": _read_first(raw_chart, ["d1Chart.houses.0.sign", "d1_chart.houses.0.sign"], "未识别"),
            "moon_sign": _read_planet_sign(raw_chart, "Moon"),
            "sun_sign": _read_planet_sign(raw_chart, "Sun"),
            "houses": houses,
            "planets": planets,
            "divisional_charts": divisional_charts,
            "raw": raw_chart,
        },
        "panchanga": panchanga,
        "dasha": dasha,
        "meta": {
            "engine": "jyotishganit",
            "ayanamsa": ayanamsa or "True Chitra Paksha",
            "available_modules": ["D1", "Panchanga", "Vimshottari Dasha", "D9", "D10"],
            "report_scope": [
                "本命结构",
                "十二宫位",
                "九大行星落点",
                "Panchanga 日历要素",
                "当前大运节奏",
                "关系与事业分盘入口",
            ],
        },
    }


def _calculate_fallback(payload: BirthChartRequest, birth_dt: datetime, reason: str) -> dict[str, Any]:
    seed = (
        birth_dt.toordinal()
        + birth_dt.hour * 13
        + birth_dt.minute
        + floor((payload.latitude + 90) * 10)
        + floor((payload.longitude + 180) * 10)
    )
    lagna_index = seed % 12
    moon_index = (seed + birth_dt.month + birth_dt.day) % 12
    nakshatra_index = seed % 27
    houses = _fallback_houses(lagna_index)
    planets = _fallback_planets(lagna_index, moon_index, birth_dt)
    current_dasha = f"{NAKSHATRAS[nakshatra_index]} Mahadasha"

    return {
        "profile": _profile(payload),
        "requirements": _requirements_payload(),
        "chart": {
            "lagna_sign": SIGNS[lagna_index],
            "moon_sign": SIGNS[moon_index],
            "sun_sign": SIGNS[(birth_dt.month - 1) % 12],
            "houses": houses,
            "planets": planets,
            "divisional_charts": [
                {
                    "chart_key": "d9",
                    "label": DIVISIONAL_CHART_LABELS["d9"],
                    "ascendant_sign": SIGNS[(lagna_index + 3) % 12],
                    "source_house": 7,
                    "focus": "用于补充关系、承诺与成熟后的相处结构。",
                },
                {
                    "chart_key": "d10",
                    "label": DIVISIONAL_CHART_LABELS["d10"],
                    "ascendant_sign": SIGNS[(lagna_index + 5) % 12],
                    "source_house": 10,
                    "focus": "用于补充事业角色、团队位置与社会呈现。",
                },
            ],
        },
        "panchanga": {
            "nakshatra": NAKSHATRAS[nakshatra_index],
            "tithi": f"第 {(seed % 30) + 1} 月相日",
            "yoga": "演示模式",
            "karana": "演示模式",
            "vaara": birth_dt.strftime("%A"),
        },
        "dasha": {
            "current": current_dasha,
            "mahadasha": {
                "name": NAKSHATRAS[nakshatra_index],
                "start": birth_dt.date().isoformat(),
                "end": "",
            },
            "antardasha": None,
            "pratyantardasha": None,
        },
        "meta": {
            "engine": "fallback",
            "ayanamsa": "demo-only",
            "available_modules": ["D1", "Panchanga", "D9", "D10"],
            "report_scope": [
                "基础命盘结构",
                "十二宫位框架",
                "九大行星演示数据",
                "Panchanga 演示值",
            ],
            "warning": "当前环境未启用 jyotishganit，结果仅用于流程验证。",
            "fallback_reason": reason,
        },
    }


def _profile(payload: BirthChartRequest) -> dict[str, Any]:
    return {
        "name": payload.name,
        "birth_date": payload.birth_date.isoformat(),
        "birth_time": payload.birth_time.strftime("%H:%M:%S"),
        "latitude": payload.latitude,
        "longitude": payload.longitude,
        "timezone_offset": payload.timezone_offset,
    }


def _requirements_payload() -> dict[str, Any]:
    return {
        "required_inputs": [
            "出生日期",
            "出生时间",
            "出生地点",
            "经纬度",
            "时区",
        ],
        "accuracy_notes": [
            "印度星盘对出生时间敏感，分钟级误差就可能影响上升与宫位。",
            "地点需要落实到城市或坐标，时区错误会直接影响宫位与大运节奏。",
            "如果没有准确出生时间，更适合只看通用主题，不适合下细颗粒判断。",
        ],
        "what_it_generates": [
            "上升、月亮、太阳等核心识别项",
            "十二宫位与宫主信息",
            "九大行星落宫、落座与 Nakshatra",
            "Panchanga：tithi、nakshatra、yoga、karana、weekday",
            "Vimshottari Dasha 当前大运层级",
            "D9 / D10 等分盘入口",
        ],
    }


def _extract_houses(raw_chart: dict[str, Any]) -> list[dict[str, Any]]:
    houses = _read_first(raw_chart, ["d1Chart.houses", "d1_chart.houses"], [])
    if not isinstance(houses, list):
        return []

    normalized: list[dict[str, Any]] = []
    for house in houses:
        if not isinstance(house, dict):
            continue
        occupants = house.get("occupants", [])
        occupant_names = [
            occupant.get("celestialBody") or occupant.get("planet")
            for occupant in occupants
            if isinstance(occupant, dict) and (occupant.get("celestialBody") or occupant.get("planet"))
        ]
        normalized.append(
            {
                "house": int(house.get("number", 0)),
                "sign": house.get("sign", "未识别"),
                "lord": house.get("lord", "未识别"),
                "nakshatra": house.get("nakshatra", ""),
                "pada": house.get("pada"),
                "sign_degrees": _safe_number(house.get("signDegrees")),
                "bhava_bala": _safe_number(house.get("bhavaBala")),
                "purposes": house.get("purposes", []),
                "occupants": occupant_names,
                "aspects_received": [
                    {
                        "planet": aspect.get("aspecting_planet", ""),
                        "type": aspect.get("aspect_type", ""),
                    }
                    for aspect in house.get("aspectsReceived", [])
                    if isinstance(aspect, dict)
                ],
            }
        )

    return normalized


def _extract_planets(raw_chart: dict[str, Any], houses: list[dict[str, Any]]) -> list[dict[str, Any]]:
    planet_map: dict[str, dict[str, Any]] = {}
    d1_houses = _read_first(raw_chart, ["d1Chart.houses", "d1_chart.houses"], [])

    if isinstance(d1_houses, list):
        for house in d1_houses:
            if not isinstance(house, dict):
                continue
            for occupant in house.get("occupants", []):
                if not isinstance(occupant, dict):
                    continue
                name = occupant.get("celestialBody") or occupant.get("planet")
                if not isinstance(name, str) or not name:
                    continue
                planet_map[name] = {
                    "planet": name,
                    "house": occupant.get("house") or house.get("number"),
                    "sign": occupant.get("sign", house.get("sign", "未识别")),
                    "degrees": _safe_number(occupant.get("signDegrees")),
                    "nakshatra": occupant.get("nakshatra", ""),
                    "pada": occupant.get("pada"),
                    "motion_type": occupant.get("motion_type", ""),
                    "dignity": _read_nested(occupant, "dignities.dignity", ""),
                    "lordship_houses": occupant.get("hasLordshipHouses", []),
                    "conjuncts": occupant.get("conjuncts", []),
                }

    for house in houses:
        for planet_name in house.get("occupants", []):
            if planet_name not in planet_map:
                planet_map[planet_name] = {
                    "planet": planet_name,
                    "house": house.get("house"),
                    "sign": house.get("sign"),
                    "degrees": None,
                    "nakshatra": "",
                    "pada": None,
                    "motion_type": "",
                    "dignity": "",
                    "lordship_houses": [],
                    "conjuncts": [],
                }

    def sort_key(item: dict[str, Any]) -> tuple[int, str]:
        planet_name = item.get("planet", "")
        try:
            return (PLANET_ORDER.index(planet_name), planet_name)
        except ValueError:
            return (len(PLANET_ORDER), planet_name)

    return sorted(planet_map.values(), key=sort_key)


def _extract_panchanga(raw_chart: dict[str, Any]) -> dict[str, Any]:
    return {
        "nakshatra": _read_nested(raw_chart, "panchanga.nakshatra", "未识别"),
        "tithi": _read_nested(raw_chart, "panchanga.tithi", "未识别"),
        "yoga": _read_nested(raw_chart, "panchanga.yoga", "未识别"),
        "karana": _read_nested(raw_chart, "panchanga.karana", "未识别"),
        "vaara": _read_nested(raw_chart, "panchanga.vaara", "未识别"),
    }


def _extract_dasha(raw_chart: dict[str, Any]) -> dict[str, Any]:
    current = _read_nested(raw_chart, "dashas.current", None)
    if not isinstance(current, dict):
        return {
            "current": "未识别",
            "mahadasha": None,
            "antardasha": None,
            "pratyantardasha": None,
        }

    mahadashas = current.get("mahadashas")
    if not isinstance(mahadashas, dict) or not mahadashas:
        return {
            "current": "未识别",
            "mahadasha": None,
            "antardasha": None,
            "pratyantardasha": None,
        }

    maha_name, maha_payload = next(iter(mahadashas.items()))
    antardasha = None
    pratyantardasha = None
    current_label = f"{maha_name} Mahadasha"

    if isinstance(maha_payload, dict):
        antardashas = maha_payload.get("antardashas")
        if isinstance(antardashas, dict) and antardashas:
            antara_name, antara_payload = next(iter(antardashas.items()))
            antardasha = {
                "name": antara_name,
                "start": antara_payload.get("start", ""),
                "end": antara_payload.get("end", ""),
            }
            current_label = f"{maha_name} / {antara_name}"

            if isinstance(antara_payload, dict):
                pratyantardashas = antara_payload.get("pratyantardashas")
                if isinstance(pratyantardashas, dict) and pratyantardashas:
                    praty_name, praty_payload = next(iter(pratyantardashas.items()))
                    pratyantardasha = {
                        "name": praty_name,
                        "start": praty_payload.get("start", ""),
                        "end": praty_payload.get("end", ""),
                    }
                    current_label = f"{maha_name} / {antara_name} / {praty_name}"

    return {
        "current": current_label,
        "mahadasha": {
            "name": maha_name,
            "start": maha_payload.get("start", "") if isinstance(maha_payload, dict) else "",
            "end": maha_payload.get("end", "") if isinstance(maha_payload, dict) else "",
        },
        "antardasha": antardasha,
        "pratyantardasha": pratyantardasha,
    }


def _extract_divisional_charts(raw_chart: dict[str, Any]) -> list[dict[str, Any]]:
    divisional = raw_chart.get("divisionalCharts", {})
    if not isinstance(divisional, dict):
        return []

    normalized: list[dict[str, Any]] = []
    for chart_key in ["d9", "d10", "d7"]:
        chart = divisional.get(chart_key)
        if not isinstance(chart, dict):
            continue
        ascendant = chart.get("ascendant", {})
        if not isinstance(ascendant, dict):
            ascendant = {}

        normalized.append(
            {
                "chart_key": chart_key,
                "label": DIVISIONAL_CHART_LABELS.get(chart_key, chart_key.upper()),
                "ascendant_sign": ascendant.get("sign", "未识别"),
                "source_house": ascendant.get("d1HousePlacement"),
                "focus": _divisional_focus(chart_key),
            }
        )

    return normalized


def _extract_ayanamsa(raw_chart: dict[str, Any]) -> str:
    name = _read_nested(raw_chart, "ayanamsa.name", "")
    value = _read_nested(raw_chart, "ayanamsa.value", None)
    if name and value is not None:
        return f"{name} ({_safe_number(value)}°)"
    return name or ""


def _divisional_focus(chart_key: str) -> str:
    if chart_key == "d9":
        return "用于补充关系、婚姻、承诺方式和成熟后的结构。"
    if chart_key == "d10":
        return "用于补充事业路径、团队位置、职业角色与社会呈现。"
    if chart_key == "d7":
        return "用于补充延续主题、子女议题与创造性输出。"
    return "用于补充更细分的人生主题。"


def _fallback_houses(lagna_index: int) -> list[dict[str, Any]]:
    houses: list[dict[str, Any]] = []
    for offset in range(12):
        sign = SIGNS[(lagna_index + offset) % len(SIGNS)]
        houses.append(
            {
                "house": offset + 1,
                "sign": sign,
                "lord": PLANET_ORDER[offset % 7],
                "nakshatra": NAKSHATRAS[(lagna_index * 2 + offset) % len(NAKSHATRAS)],
                "pada": (offset % 4) + 1,
                "sign_degrees": round(((offset + 1) * 2.75) % 30, 2),
                "bhava_bala": round(320 + offset * 18.5, 3),
                "purposes": _house_purposes(offset + 1),
                "occupants": [],
                "aspects_received": [],
            }
        )
    return houses


def _fallback_planets(lagna_index: int, moon_index: int, birth_dt: datetime) -> list[dict[str, Any]]:
    seed = birth_dt.toordinal() + birth_dt.hour + birth_dt.minute
    planets: list[dict[str, Any]] = []
    sign_indexes = {
        "Sun": (birth_dt.month - 1) % 12,
        "Moon": moon_index,
        "Mars": (lagna_index + 3) % 12,
        "Mercury": (lagna_index + 10) % 12,
        "Jupiter": (lagna_index + 4) % 12,
        "Venus": (lagna_index + 9) % 12,
        "Saturn": (lagna_index + 7) % 12,
        "Rahu": (lagna_index + 1) % 12,
        "Ketu": (lagna_index + 7) % 12,
    }

    for index, planet_name in enumerate(PLANET_ORDER):
        house = ((sign_indexes[planet_name] - lagna_index) % 12) + 1
        planets.append(
            {
                "planet": planet_name,
                "house": house,
                "sign": SIGNS[sign_indexes[planet_name]],
                "degrees": round(((seed + index * 17) % 300) / 10, 2),
                "nakshatra": NAKSHATRAS[(seed + index) % len(NAKSHATRAS)],
                "pada": (index % 4) + 1,
                "motion_type": "retrograde" if planet_name in {"Saturn", "Rahu", "Ketu"} else "direct",
                "dignity": "demo",
                "lordship_houses": [house],
                "conjuncts": [],
            }
        )

    return planets


def _house_purposes(house: int) -> list[str]:
    mapping = {
        1: ["Dharma", "Kendra", "Trikona"],
        2: ["Artha"],
        3: ["Kama", "Upachaya"],
        4: ["Moksha", "Kendra"],
        5: ["Dharma", "Trikona"],
        6: ["Artha", "Dusthana", "Upachaya"],
        7: ["Kama", "Kendra"],
        8: ["Moksha", "Dusthana"],
        9: ["Dharma", "Trikona"],
        10: ["Artha", "Kendra", "Upachaya"],
        11: ["Kama", "Upachaya"],
        12: ["Moksha", "Dusthana"],
    }
    return mapping.get(house, [])


def _read_nested(data: Any, path: str, default: Any) -> Any:
    current = data
    for key in path.split("."):
        if isinstance(current, list):
            try:
                current = current[int(key)]
            except (ValueError, IndexError):
                return default
            continue
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current


def _read_first(data: Any, paths: list[str], default: Any) -> Any:
    for path in paths:
        value = _read_nested(data, path, default)
        if value != default:
            return value
    return default


def _read_planet_sign(data: dict[str, Any], planet: str) -> str:
    if planet == "Moon":
        panchanga_rashi = _read_nested(data, "panchanga.rashi", "未识别")
        if panchanga_rashi != "未识别":
            return panchanga_rashi

    direct_value = _read_first(data, [f"planets.{planet}.sign", f"planetPositions.{planet}.sign"], "未识别")
    if direct_value != "未识别":
        return direct_value

    houses = _read_first(data, ["d1Chart.houses", "d1_chart.houses"], [])
    if not isinstance(houses, list):
        return "未识别"

    for house in houses:
        if not isinstance(house, dict):
            continue
        occupants = house.get("occupants", [])
        if not isinstance(occupants, list):
            continue
        for occupant in occupants:
            if not isinstance(occupant, dict):
                continue
            if occupant.get("celestialBody") == planet or occupant.get("planet") == planet:
                sign = occupant.get("sign")
                return sign if isinstance(sign, str) else "未识别"

    return "未识别"


def _safe_number(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return round(float(value), 3)
    except (TypeError, ValueError):
        return None
