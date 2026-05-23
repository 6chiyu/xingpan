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
    "d2": "Hora 财富与资源结构",
    "d3": "Drekkana 执行力与手足主题",
    "d4": "Chaturthamsa 家宅与根基",
    "d7": "Saptamsa 子女/延续主题",
    "d9": "Navamsa 婚姻与成熟结构",
    "d10": "Dasamsa 事业与社会角色",
    "d12": "Dvadasamsa 家族与原生脉络",
    "d16": "Shodasamsa 享受与舒适度",
    "d20": "Vimsamsa 精神与修行倾向",
    "d24": "Chaturvimshamsa 学习与知识结构",
    "d27": "Bhamsha 内在力量与韧性",
    "d30": "Trimsamsa 隐性缺口与压力主题",
    "d40": "Khavedamsa 母系与细微福德",
    "d45": "Akshavedamsa 父系与原生精微",
    "d60": "Shashtiamsa 深层业力与根底",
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

ENGLISH_SIGNS = [
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
]

SIGN_INDEX_BY_NAME = {name: index for index, name in enumerate(ENGLISH_SIGNS)}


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
    ashtakavarga = _extract_ashtakavarga(raw_chart)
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
            "ashtakavarga": ashtakavarga,
            "raw": raw_chart,
        },
        "panchanga": panchanga,
        "dasha": dasha,
        "meta": {
            "engine": "jyotishganit",
            "ayanamsa": ayanamsa or "True Chitra Paksha",
            "available_modules": [
                "D1",
                "Panchanga",
                "Vimshottari Dasha",
                "Ashtakavarga",
                *[item.get("chart_key", "").upper() for item in divisional_charts if item.get("chart_key")],
            ],
            "report_scope": [
                "本命结构",
                "十二宫位",
                "九大行星落点",
                "Panchanga 日历要素",
                "当前大运节奏",
                "Ashtakavarga 分值面板",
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
            "ashtakavarga": _fallback_ashtakavarga(),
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
            "available_modules": ["D1", "Panchanga", "D9", "D10", "Ashtakavarga"],
            "report_scope": [
                "基础命盘结构",
                "十二宫位框架",
                "九大行星演示数据",
                "Panchanga 演示值",
                "Ashtakavarga 演示值",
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
                "lord_placed_sign": house.get("lordPlacedSign", ""),
                "lord_placed_house": house.get("lordPlacedHouse"),
                "nakshatra": house.get("nakshatra", ""),
                "pada": house.get("pada"),
                "nakshatra_deity": house.get("nakshatraDeity", ""),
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

    return _enrich_house_cusps(normalized)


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
                    "nakshatra_deity": occupant.get("nakshatraDeity", ""),
                    "motion_type": occupant.get("motion_type", ""),
                    "dignity": _read_nested(occupant, "dignities.dignity", ""),
                    "lordship_houses": occupant.get("hasLordshipHouses", []),
                    "conjuncts": occupant.get("conjuncts", []),
                    "aspects_gives": _normalize_aspects(_read_nested(occupant, "aspects.gives", [])),
                    "aspects_receives": _normalize_aspects(
                        _read_nested(occupant, "aspects.receives", []),
                        source_key="from_planet",
                        target_house_key="from_house",
                    ),
                    "shadbala_total": _safe_number(_read_nested(occupant, "shadbala.Shadbala.Total", None)),
                    "shadbala_rupas": _safe_number(_read_nested(occupant, "shadbala.Shadbala.Rupas", None)),
                    "shadbala_min_required": _safe_number(
                        _read_nested(occupant, "shadbala.Shadbala.MinRequired", None)
                    ),
                    "shadbala_meets_requirement": _read_nested(
                        occupant, "shadbala.Shadbala.MeetsRequirement", ""
                    ),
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
                    "nakshatra_deity": "",
                    "motion_type": "",
                    "dignity": "",
                    "lordship_houses": [],
                    "conjuncts": [],
                    "aspects_gives": [],
                    "aspects_receives": [],
                    "shadbala_total": None,
                    "shadbala_rupas": None,
                    "shadbala_min_required": None,
                    "shadbala_meets_requirement": "",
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
    balance = _read_nested(raw_chart, "dashas.balance", {})
    upcoming = _read_nested(raw_chart, "dashas.upcoming", {})
    all_dashas = _read_nested(raw_chart, "dashas.all", {})
    if not isinstance(current, dict):
        return {
            "current": "未识别",
            "mahadasha": None,
            "antardasha": None,
            "pratyantardasha": None,
            "balance": balance if isinstance(balance, dict) else {},
            "upcoming": upcoming if isinstance(upcoming, dict) else {},
            "all": all_dashas if isinstance(all_dashas, dict) else {},
        }

    mahadashas = current.get("mahadashas")
    if not isinstance(mahadashas, dict) or not mahadashas:
        return {
            "current": "未识别",
            "mahadasha": None,
            "antardasha": None,
            "pratyantardasha": None,
            "balance": balance if isinstance(balance, dict) else {},
            "upcoming": upcoming if isinstance(upcoming, dict) else {},
            "all": all_dashas if isinstance(all_dashas, dict) else {},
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
        "balance": balance if isinstance(balance, dict) else {},
        "upcoming": upcoming if isinstance(upcoming, dict) else {},
        "all": all_dashas if isinstance(all_dashas, dict) else {},
    }


def _extract_divisional_charts(raw_chart: dict[str, Any]) -> list[dict[str, Any]]:
    divisional = raw_chart.get("divisionalCharts", {})
    if not isinstance(divisional, dict):
        return []

    normalized: list[dict[str, Any]] = []
    for chart_key in sorted(divisional.keys(), key=_divisional_sort_key):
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


def _extract_ashtakavarga(raw_chart: dict[str, Any]) -> dict[str, Any]:
    source = raw_chart.get("ashtakavarga", {})
    if not isinstance(source, dict):
        return {"sav": {}, "bhav": {}}

    bhav = {
        key: value
        for key, value in source.items()
        if key.endswith("Bhav") and isinstance(value, dict)
    }
    sav = source.get("sav", {})
    return {
        "sav": sav if isinstance(sav, dict) else {},
        "bhav": bhav,
    }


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


def _divisional_sort_key(chart_key: str) -> tuple[int, str]:
    if chart_key.startswith("d") and chart_key[1:].isdigit():
        return (int(chart_key[1:]), chart_key)
    return (999, chart_key)


def _fallback_houses(lagna_index: int) -> list[dict[str, Any]]:
    houses: list[dict[str, Any]] = []
    for offset in range(12):
        sign = SIGNS[(lagna_index + offset) % len(SIGNS)]
        houses.append(
            {
                "house": offset + 1,
                "sign": sign,
                "lord": PLANET_ORDER[offset % 7],
                "lord_placed_sign": "",
                "lord_placed_house": None,
                "nakshatra": NAKSHATRAS[(lagna_index * 2 + offset) % len(NAKSHATRAS)],
                "pada": (offset % 4) + 1,
                "nakshatra_deity": _nakshatra_deity_from_name(
                    NAKSHATRAS[(lagna_index * 2 + offset) % len(NAKSHATRAS)]
                ),
                "sign_degrees": round(((offset + 1) * 2.75) % 30, 2),
                "bhava_bala": round(320 + offset * 18.5, 3),
                "purposes": _house_purposes(offset + 1),
                "occupants": [],
                "aspects_received": [],
            }
        )
    return houses


def _fallback_ashtakavarga() -> dict[str, Any]:
    sav = {
        sign: 24 + (index % 6) * 2
        for index, sign in enumerate(ENGLISH_SIGNS)
    }
    bhav = {
        key: {sign: 2 + ((index + offset) % 5) for offset, sign in enumerate(ENGLISH_SIGNS)}
        for index, key in enumerate(
            ["sunBhav", "moonBhav", "marsBhav", "mercuryBhav", "jupiterBhav", "venusBhav", "saturnBhav"]
        )
    }
    return {"sav": sav, "bhav": bhav}


def _enrich_house_cusps(houses: list[dict[str, Any]]) -> list[dict[str, Any]]:
    anchor_house = next(
        (
            house
            for house in houses
            if isinstance(house.get("sign_degrees"), (int, float))
            and isinstance(house.get("house"), int)
        ),
        None,
    )
    if anchor_house is None:
        return houses

    anchor_degrees = _safe_number(anchor_house.get("sign_degrees"))
    anchor_house_number = anchor_house.get("house")
    if anchor_degrees is None or not isinstance(anchor_house_number, int):
        return houses

    for house in houses:
        house_number = house.get("house")
        sign_name = house.get("sign")
        if not isinstance(house_number, int) or not isinstance(sign_name, str):
            continue

        if house.get("sign_degrees") is None:
            house["sign_degrees"] = anchor_degrees

        zodiac_longitude = _house_zodiac_longitude(sign_name, house.get("sign_degrees"))
        if zodiac_longitude is None:
            continue

        if not house.get("nakshatra"):
            house["nakshatra"] = _nakshatra_from_longitude(zodiac_longitude)
        if house.get("pada") is None:
            house["pada"] = _pada_from_longitude(zodiac_longitude)
        if not house.get("nakshatra_deity"):
            house["nakshatra_deity"] = _nakshatra_deity_from_name(house.get("nakshatra"))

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
                "nakshatra_deity": _nakshatra_deity_from_name(
                    NAKSHATRAS[(seed + index) % len(NAKSHATRAS)]
                ),
                "motion_type": "retrograde" if planet_name in {"Saturn", "Rahu", "Ketu"} else "direct",
                "dignity": "demo",
                "lordship_houses": [house],
                "conjuncts": [],
                "aspects_gives": [],
                "aspects_receives": [],
                "shadbala_total": None,
                "shadbala_rupas": None,
                "shadbala_min_required": None,
                "shadbala_meets_requirement": "",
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


def _house_zodiac_longitude(sign_name: str, sign_degrees: Any) -> float | None:
    sign_index = SIGN_INDEX_BY_NAME.get(sign_name)
    degree_value = _safe_number(sign_degrees)
    if sign_index is None or degree_value is None:
        return None
    return sign_index * 30 + degree_value


def _nakshatra_from_longitude(zodiac_longitude: float) -> str:
    normalized = zodiac_longitude % 360
    nakshatra_span = 360 / 27
    nakshatra_index = int(normalized / nakshatra_span) % len(NAKSHATRAS)
    return NAKSHATRAS[nakshatra_index]


def _pada_from_longitude(zodiac_longitude: float) -> int:
    normalized = zodiac_longitude % 360
    pada_span = (360 / 27) / 4
    return int((normalized % (360 / 27)) / pada_span) + 1


def _nakshatra_deity_from_name(nakshatra_name: Any) -> str:
    if not isinstance(nakshatra_name, str):
        return ""

    mapping = {
        "Ashwini": "Ashvins",
        "Bharani": "Yama",
        "Krittika": "Agni",
        "Rohini": "Brahma",
        "Mrigashira": "Soma",
        "Ardra": "Rudra",
        "Punarvasu": "Aditi",
        "Pushya": "Brihaspati",
        "Ashlesha": "Nagas",
        "Magha": "Pitris",
        "Purva Phalguni": "Bhaga",
        "Uttara Phalguni": "Aryaman",
        "Hasta": "Surya",
        "Chitra": "Tvashtar",
        "Swati": "Vayu",
        "Vishakha": "Indra-Agni",
        "Anuradha": "Mitra",
        "Jyeshtha": "Indra",
        "Mula": "Nirriti",
        "Purva Ashadha": "Apah",
        "Uttara Ashadha": "Vishvadevas",
        "Shravana": "Vishnu",
        "Dhanishta": "Vasus",
        "Shatabhisha": "Varuna",
        "Purva Bhadrapada": "Aja Ekapada",
        "Uttara Bhadrapada": "Ahirbudhnya",
        "Revati": "Pushan",
    }
    return mapping.get(nakshatra_name, "")


def _normalize_aspects(
    aspects: Any,
    source_key: str = "to_planet",
    target_house_key: str = "to_house",
) -> list[dict[str, Any]]:
    if not isinstance(aspects, list):
        return []

    normalized: list[dict[str, Any]] = []
    for aspect in aspects:
        if not isinstance(aspect, dict):
            continue
        normalized.append(
            {
                "planet": aspect.get(source_key, ""),
                "house": aspect.get(target_house_key),
                "type": aspect.get("aspect_type", ""),
            }
        )
    return normalized
