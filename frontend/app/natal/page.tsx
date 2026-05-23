"use client";

import Link from "next/link";
import { type FormEvent, useState } from "react";
import {
  ArrowLeft,
  Loader2,
  LocateFixed,
  Orbit,
  Sparkles,
  Star,
} from "lucide-react";

type HouseItem = {
  house: number;
  sign: string;
  lord: string;
  nakshatra: string;
  pada: number | null;
  sign_degrees: number | null;
  bhava_bala: number | null;
  occupants: string[];
};

type PlanetItem = {
  planet: string;
  house: number;
  sign: string;
  degrees: number | null;
  nakshatra: string;
  pada: number | null;
  motion_type: string;
  dignity: string;
  lordship_houses: number[];
};

type DivisionalChartItem = {
  chart_key: string;
  label: string;
  ascendant_sign: string;
  source_house: number | null;
  focus: string;
};

type BirthChartResult = {
  profile: {
    name: string;
    birth_date: string;
    birth_time: string;
    latitude: number;
    longitude: number;
    timezone_offset: number;
  };
  chart: {
    lagna_sign: string;
    moon_sign: string;
    sun_sign: string;
    houses: HouseItem[];
    planets: PlanetItem[];
    divisional_charts: DivisionalChartItem[];
  };
  panchanga: {
    nakshatra: string;
    tithi: string;
    yoga: string;
    karana: string;
    vaara: string;
  };
  dasha: {
    current: string;
    mahadasha: {
      name: string;
      start: string;
      end: string;
    } | null;
    antardasha: {
      name: string;
      start: string;
      end: string;
    } | null;
    pratyantardasha: {
      name: string;
      start: string;
      end: string;
    } | null;
  };
  meta: {
    engine: string;
    ayanamsa: string;
    available_modules: string[];
    report_scope: string[];
    warning?: string;
  };
};

type ReadingFocus = "core" | "career" | "love";

type ChartReadingResult = {
  answer: string;
  model: string;
  focus: ReadingFocus;
  skill_bundle: {
    name: string;
    path: string;
    mode: string;
  };
};

const apiBaseUrl =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

const readingPrompts: Record<ReadingFocus, string> = {
  core: "请基于这张印度星盘做一份整体解读，重点说明核心性格、优势、风险和下一步观察重点。",
  career:
    "请基于这张印度星盘做一份事业解读，重点说明职业结构、适合的方向、当前阶段和行动建议。",
  love: "请基于这张印度星盘做一份感情解读，重点说明关系模式、伴侣主题、当前窗口和行动建议。",
};

function formatTimezoneOffset(rawOffset: number) {
  const sign = rawOffset >= 0 ? "+" : "-";
  const absolute = Math.abs(rawOffset);
  const hours = Math.trunc(absolute);
  const minutes = Math.round((absolute - hours) * 60);
  return `UTC${sign}${hours}${minutes ? `:${String(minutes).padStart(2, "0")}` : ""}`;
}

export default function NatalPage() {
  const [name, setName] = useState("");
  const [birthDate, setBirthDate] = useState("1996-07-04");
  const [birthTime, setBirthTime] = useState("09:10");
  const [locationName, setLocationName] = useState("");
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [timezone, setTimezone] = useState("8");
  const [result, setResult] = useState<BirthChartResult | null>(null);
  const [readingFocus, setReadingFocus] = useState<ReadingFocus>("core");
  const [readingResult, setReadingResult] = useState<ChartReadingResult | null>(
    null
  );
  const [isLoadingChart, setIsLoadingChart] = useState(false);
  const [isLoadingReading, setIsLoadingReading] = useState(false);
  const [isLocating, setIsLocating] = useState(false);
  const [error, setError] = useState("");
  const [readingError, setReadingError] = useState("");
  const [locationMessage, setLocationMessage] = useState("");

  const canGenerate =
    Boolean(name.trim()) &&
    Boolean(locationName.trim()) &&
    Boolean(birthDate) &&
    Boolean(birthTime) &&
    Boolean(latitude) &&
    Boolean(longitude) &&
    Boolean(timezone);

  async function requestReading(chart: BirthChartResult, focus: ReadingFocus) {
    setIsLoadingReading(true);
    setReadingFocus(focus);
    setReadingError("");

    try {
      const response = await fetch(`${apiBaseUrl}/api/v1/chart-reading`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          focus,
          question: readingPrompts[focus],
          location_name: locationName.trim(),
          chart,
        }),
      });

      if (!response.ok) {
        throw new Error("AI 解盘暂时不可用");
      }

      const payload = (await response.json()) as { data: ChartReadingResult };
      setReadingResult(payload.data);
    } catch (nextError) {
      setReadingResult(null);
      setReadingError(
        nextError instanceof Error ? nextError.message : "AI 解盘失败"
      );
    } finally {
      setIsLoadingReading(false);
    }
  }

  function handleAutoLocation() {
    setLocationMessage("");

    if (!navigator.geolocation) {
      setLocationMessage("当前浏览器不支持定位，请手动填写地点与坐标。");
      return;
    }

    setIsLocating(true);

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const nextLatitude = position.coords.latitude.toFixed(4);
        const nextLongitude = position.coords.longitude.toFixed(4);
        const nextTimezone = String(-(new Date().getTimezoneOffset() / 60));

        setLatitude(nextLatitude);
        setLongitude(nextLongitude);
        setTimezone(nextTimezone);
        setLocationName((current) => current.trim() || "浏览器自动定位");
        setLocationMessage("已自动填入经纬度和当前时区，你仍然可以手动修改。");
        setIsLocating(false);
      },
      () => {
        setLocationMessage("定位失败，请检查浏览器权限后重试，或手动填写。");
        setIsLocating(false);
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setReadingError("");
    setReadingResult(null);
    setResult(null);

    if (!canGenerate) {
      setError("请先填写完整的出生信息和坐标。");
      return;
    }

    setIsLoadingChart(true);

    try {
      const response = await fetch(`${apiBaseUrl}/api/v1/birth-chart`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: name.trim(),
          birth_date: birthDate,
          birth_time: birthTime,
          latitude: Number(latitude),
          longitude: Number(longitude),
          timezone_offset: Number(timezone),
        }),
      });

      if (!response.ok) {
        throw new Error("印度星盘生成失败");
      }

      const payload = (await response.json()) as { data: BirthChartResult };
      setResult(payload.data);
      void requestReading(payload.data, "core");
    } catch (nextError) {
      setError(
        nextError instanceof Error ? nextError.message : "印度星盘生成失败"
      );
    } finally {
      setIsLoadingChart(false);
    }
  }

  return (
    <main className="min-h-screen px-4 py-6 md:px-8 md:py-8">
      <div className="mx-auto max-w-6xl">
        <Link
          className="focus-ring inline-flex items-center gap-2 text-sm text-black/62"
          href="/"
        >
          <ArrowLeft aria-hidden="true" className="h-4 w-4" />
          返回首页
        </Link>

        <section className="mt-6 grid gap-6 lg:grid-cols-[0.88fr_1.12fr]">
          <div className="glass-panel rounded-[32px] p-6 md:p-8">
            <p className="text-xs uppercase tracking-[0.24em] text-[#A16207]">
              Chart Workspace
            </p>
            <h1 className="mt-4 text-5xl leading-[0.96] text-[#0C0A09]">
              生成你的新盘
            </h1>
            <p className="mt-4 text-sm leading-7 text-black/66">
              这里只做一件事：把出生信息转换成一张可核对、可继续深读的印度命盘。
            </p>

            <form
              className="mt-8 grid gap-4"
              onSubmit={(event) => void handleSubmit(event)}
            >
              <div className="grid gap-4 sm:grid-cols-2">
                <label
                  className="grid gap-2 text-sm font-medium"
                  htmlFor="name"
                >
                  姓名
                  <input
                    className="focus-ring h-12 rounded-2xl border border-black/10 bg-white/70 px-4 text-sm outline-none"
                    id="name"
                    onChange={(event) => setName(event.target.value)}
                    placeholder="例如：小林"
                    required
                    value={name}
                  />
                </label>
                <label
                  className="grid gap-2 text-sm font-medium"
                  htmlFor="location"
                >
                  出生地点
                  <input
                    className="focus-ring h-12 rounded-2xl border border-black/10 bg-white/70 px-4 text-sm outline-none"
                    id="location"
                    onChange={(event) => setLocationName(event.target.value)}
                    placeholder="例如：上海，中国"
                    required
                    value={locationName}
                  />
                </label>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <label
                  className="grid gap-2 text-sm font-medium"
                  htmlFor="birth-date"
                >
                  出生日期
                  <input
                    className="focus-ring h-12 rounded-2xl border border-black/10 bg-white/70 px-4 text-sm outline-none"
                    id="birth-date"
                    onChange={(event) => setBirthDate(event.target.value)}
                    required
                    type="date"
                    value={birthDate}
                  />
                </label>
                <label
                  className="grid gap-2 text-sm font-medium"
                  htmlFor="birth-time"
                >
                  出生时间
                  <input
                    className="focus-ring h-12 rounded-2xl border border-black/10 bg-white/70 px-4 text-sm outline-none"
                    id="birth-time"
                    onChange={(event) => setBirthTime(event.target.value)}
                    required
                    type="time"
                    value={birthTime}
                  />
                </label>
              </div>

              <div className="rounded-[26px] border border-black/8 bg-white/60 p-4">
                <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
                  <div>
                    <p className="text-sm font-medium text-[#0C0A09]">
                      位置支持自动获取，也支持手动修改
                    </p>
                    <p className="mt-1 text-sm text-black/58">
                      自动定位会填入经纬度与当前时区，地点名称你可以继续手动改。
                    </p>
                  </div>
                  <button
                    className="focus-ring inline-flex h-11 items-center justify-center gap-2 rounded-full border border-black/10 bg-white/78 px-5 text-sm font-medium text-black/72 disabled:opacity-60"
                    disabled={isLocating}
                    onClick={handleAutoLocation}
                    type="button"
                  >
                    {isLocating ? (
                      <Loader2
                        aria-hidden="true"
                        className="h-4 w-4 animate-spin"
                      />
                    ) : (
                      <LocateFixed aria-hidden="true" className="h-4 w-4" />
                    )}
                    {isLocating ? "正在定位..." : "自动获取位置"}
                  </button>
                </div>
                {locationMessage ? (
                  <p className="mt-3 text-sm text-[#A16207]">
                    {locationMessage}
                  </p>
                ) : null}
              </div>

              <div className="grid gap-4 sm:grid-cols-3">
                <label
                  className="grid gap-2 text-sm font-medium"
                  htmlFor="latitude"
                >
                  纬度
                  <input
                    className="focus-ring h-12 rounded-2xl border border-black/10 bg-white/70 px-4 text-sm outline-none"
                    id="latitude"
                    onChange={(event) => setLatitude(event.target.value)}
                    placeholder="31.2304"
                    required
                    step="any"
                    type="number"
                    value={latitude}
                  />
                </label>
                <label
                  className="grid gap-2 text-sm font-medium"
                  htmlFor="longitude"
                >
                  经度
                  <input
                    className="focus-ring h-12 rounded-2xl border border-black/10 bg-white/70 px-4 text-sm outline-none"
                    id="longitude"
                    onChange={(event) => setLongitude(event.target.value)}
                    placeholder="121.4737"
                    required
                    step="any"
                    type="number"
                    value={longitude}
                  />
                </label>
                <label
                  className="grid gap-2 text-sm font-medium"
                  htmlFor="timezone"
                >
                  时区
                  <input
                    className="focus-ring h-12 rounded-2xl border border-black/10 bg-white/70 px-4 text-sm outline-none"
                    id="timezone"
                    onChange={(event) => setTimezone(event.target.value)}
                    placeholder="8"
                    required
                    step="0.5"
                    type="number"
                    value={timezone}
                  />
                </label>
              </div>

              <button
                className="focus-ring inline-flex h-12 items-center justify-center gap-2 rounded-full bg-[#1C1917] px-6 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-60"
                disabled={!canGenerate || isLoadingChart}
                type="submit"
              >
                {isLoadingChart ? (
                  <Loader2
                    aria-hidden="true"
                    className="h-4 w-4 animate-spin"
                  />
                ) : (
                  <Orbit aria-hidden="true" className="h-4 w-4" />
                )}
                {isLoadingChart ? "正在生成新盘..." : "生成新盘"}
              </button>

              {error ? (
                <p
                  className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
                  role="alert"
                >
                  {error}
                </p>
              ) : null}
            </form>
          </div>

          <div className="glass-panel rounded-[32px] p-6 md:p-8">
            <p className="text-xs uppercase tracking-[0.24em] text-[#A16207]">
              Premium Logic
            </p>
            <h2 className="mt-4 text-4xl leading-tight text-[#0C0A09]">
              免费排盘，付费深读
            </h2>
            <div className="mt-6 grid gap-3">
              {[
                "免费层先把盘面结构真实生成出来，而不是只给一句 AI 摘要。",
                "AI 深度解盘是升级层，适合承接整体、事业、感情三类高意图问题。",
                "如果后面要做支付，直接在这条升级路径上接即可，不需要再拆新的产品线。",
              ].map((item) => (
                <div
                  className="rounded-2xl border border-black/8 bg-white/72 px-4 py-4 text-sm leading-7 text-black/68"
                  key={item}
                >
                  {item}
                </div>
              ))}
            </div>
            <Link
              className="focus-ring mt-6 inline-flex h-12 items-center gap-2 rounded-full bg-[#A16207] px-6 text-sm font-semibold text-white"
              href="/pricing"
            >
              <Sparkles aria-hidden="true" className="h-4 w-4" />
              查看 AI 付费方案
            </Link>
          </div>
        </section>

        {result ? (
          <>
            <section className="mt-6 glass-panel rounded-[32px] p-6 md:p-8">
              <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
                <div>
                  <p className="text-xs uppercase tracking-[0.24em] text-[#A16207]">
                    Chart Summary
                  </p>
                  <h2 className="mt-3 text-4xl text-[#0C0A09]">
                    {result.profile.name} 的印度星盘
                  </h2>
                  <p className="mt-3 text-sm leading-7 text-black/66">
                    {result.profile.birth_date} {result.profile.birth_time} ·{" "}
                    {locationName}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {result.meta.available_modules.map((item) => (
                    <span
                      className="rounded-full border border-black/8 bg-white/72 px-3 py-1 text-xs uppercase tracking-[0.12em] text-black/56"
                      key={item}
                    >
                      {item}
                    </span>
                  ))}
                </div>
              </div>

              <div className="mt-6 grid gap-4 md:grid-cols-4">
                {[
                  ["上升", result.chart.lagna_sign],
                  ["月亮", result.chart.moon_sign],
                  ["太阳", result.chart.sun_sign],
                  ["当前大运", result.dasha.current],
                ].map(([label, value]) => (
                  <div
                    className="rounded-[24px] border border-black/8 bg-white/72 p-4"
                    key={label}
                  >
                    <p className="text-xs uppercase tracking-[0.14em] text-black/42">
                      {label}
                    </p>
                    <p className="mt-3 text-2xl text-[#0C0A09]">{value}</p>
                  </div>
                ))}
              </div>

              <div className="mt-4 flex flex-wrap gap-4 text-xs uppercase tracking-[0.12em] text-black/42">
                <span>Engine: {result.meta.engine}</span>
                <span>Ayanamsa: {result.meta.ayanamsa}</span>
                <span>
                  {formatTimezoneOffset(result.profile.timezone_offset)}
                </span>
              </div>
            </section>

            <section className="mt-6 glass-panel rounded-[32px] p-6 md:p-8">
              <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
                <div>
                  <p className="text-xs uppercase tracking-[0.24em] text-[#A16207]">
                    AI Reading
                  </p>
                  <h3 className="mt-3 text-4xl text-[#0C0A09]">深度解盘</h3>
                  <p className="mt-3 text-sm leading-7 text-black/66">
                    当前展示的是可直接承接付费升级的解盘层，分为整体、事业和感情三条焦点线。
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {[
                    ["core", "整体"],
                    ["career", "事业"],
                    ["love", "感情"],
                  ].map(([focus, label]) => (
                    <button
                      className={`focus-ring rounded-full px-4 py-2 text-sm font-medium ${
                        readingFocus === focus
                          ? "bg-[#1C1917] text-white"
                          : "border border-black/10 bg-white/72 text-black/68"
                      }`}
                      disabled={isLoadingReading}
                      key={focus}
                      onClick={() =>
                        void requestReading(result, focus as ReadingFocus)
                      }
                      type="button"
                    >
                      {label}
                    </button>
                  ))}
                </div>
              </div>

              {isLoadingReading ? (
                <div className="mt-6 inline-flex items-center gap-2 rounded-2xl border border-black/8 bg-white/72 px-4 py-3 text-sm text-black/60">
                  <Loader2
                    aria-hidden="true"
                    className="h-4 w-4 animate-spin"
                  />
                  正在生成 AI 解盘...
                </div>
              ) : null}

              {readingError ? (
                <p
                  className="mt-6 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
                  role="alert"
                >
                  {readingError}
                </p>
              ) : null}

              {readingResult ? (
                <div className="mt-6 rounded-[28px] border border-black/8 bg-white/78 p-5">
                  <div className="flex flex-wrap gap-3 text-xs uppercase tracking-[0.12em] text-black/42">
                    <span>Model: {readingResult.model}</span>
                    <span>Skill: {readingResult.skill_bundle.name}</span>
                    <span>
                      {readingResult.skill_bundle.mode === "deepseek"
                        ? "DeepSeek"
                        : "Local Fallback"}
                    </span>
                  </div>
                  <div className="mt-4 whitespace-pre-line text-sm leading-8 text-black/76">
                    {readingResult.answer}
                  </div>
                </div>
              ) : null}
            </section>

            <section className="mt-6 grid gap-6 lg:grid-cols-[0.78fr_0.22fr]">
              <div className="glass-panel rounded-[32px] p-6 md:p-8">
                <p className="text-xs uppercase tracking-[0.24em] text-[#A16207]">
                  Panchanga
                </p>
                <div className="mt-5 grid gap-3 sm:grid-cols-5">
                  {[
                    ["Nakshatra", result.panchanga.nakshatra],
                    ["Tithi", result.panchanga.tithi],
                    ["Yoga", result.panchanga.yoga],
                    ["Karana", result.panchanga.karana],
                    ["Weekday", result.panchanga.vaara],
                  ].map(([label, value]) => (
                    <div
                      className="rounded-[22px] border border-black/8 bg-white/72 p-4"
                      key={label}
                    >
                      <p className="text-xs uppercase tracking-[0.12em] text-black/42">
                        {label}
                      </p>
                      <p className="mt-3 text-sm leading-7 text-black/76">
                        {value}
                      </p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="glass-panel rounded-[32px] p-6 md:p-8">
                <p className="text-xs uppercase tracking-[0.24em] text-[#A16207]">
                  Divisional
                </p>
                <div className="mt-5 grid gap-3">
                  {result.chart.divisional_charts.map((item) => (
                    <div
                      className="rounded-[22px] border border-black/8 bg-white/72 p-4"
                      key={item.chart_key}
                    >
                      <p className="text-sm font-medium text-[#0C0A09]">
                        {item.label}
                      </p>
                      <p className="mt-2 text-sm text-black/64">
                        Asc: {item.ascendant_sign}
                      </p>
                      <p className="mt-2 text-sm leading-7 text-black/60">
                        {item.focus}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            </section>

            <section className="mt-6 grid gap-6 pb-12 md:grid-cols-2">
              <div className="glass-panel rounded-[32px] p-6 md:p-8">
                <p className="text-xs uppercase tracking-[0.24em] text-[#A16207]">
                  Houses
                </p>
                <div className="mt-5 grid gap-3">
                  {result.chart.houses.slice(0, 6).map((house) => (
                    <article
                      className="rounded-[22px] border border-black/8 bg-white/72 p-4"
                      key={house.house}
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <p className="text-xs uppercase tracking-[0.12em] text-black/42">
                            第 {house.house} 宫
                          </p>
                          <h4 className="mt-2 text-2xl text-[#0C0A09]">
                            {house.sign}
                          </h4>
                        </div>
                        <span className="rounded-full border border-black/8 px-3 py-1 text-xs text-black/56">
                          宫主 {house.lord}
                        </span>
                      </div>
                      <p className="mt-4 text-sm leading-7 text-black/66">
                        Nakshatra {house.nakshatra || "未识别"} · Pada{" "}
                        {house.pada ?? "未识别"} · 落入行星{" "}
                        {house.occupants.length > 0
                          ? house.occupants.join("、")
                          : "无"}
                      </p>
                    </article>
                  ))}
                </div>
              </div>

              <div className="glass-panel rounded-[32px] p-6 md:p-8">
                <p className="text-xs uppercase tracking-[0.24em] text-[#A16207]">
                  Planets
                </p>
                <div className="mt-5 grid gap-3">
                  {result.chart.planets.slice(0, 6).map((planet) => (
                    <article
                      className="rounded-[22px] border border-black/8 bg-white/72 p-4"
                      key={planet.planet}
                    >
                      <div className="flex items-start justify-between gap-3">
                        <h4 className="text-2xl text-[#0C0A09]">
                          {planet.planet}
                        </h4>
                        <span className="rounded-full border border-black/8 px-3 py-1 text-xs text-black/56">
                          第 {planet.house} 宫
                        </span>
                      </div>
                      <p className="mt-4 text-sm leading-7 text-black/66">
                        {planet.sign} · {planet.nakshatra || "未识别"} ·{" "}
                        {planet.motion_type || "未识别"} ·{" "}
                        {planet.dignity || "未识别"}
                      </p>
                    </article>
                  ))}
                </div>
              </div>
            </section>
          </>
        ) : null}

        <section className="mt-6 pb-12">
          <div className="glass-panel rounded-[32px] p-6 md:p-8">
            <div className="flex items-center gap-3">
              <Star aria-hidden="true" className="h-5 w-5 text-[#A16207]" />
              <p className="text-sm font-medium text-black/70">下一步建议</p>
            </div>
            <p className="mt-4 max-w-3xl text-sm leading-7 text-black/66">
              如果你后面要做真正的付费转化，可以把“整体 / 事业 / 感情”三条 AI
              深读线做成付费解锁项，而免费层继续只保留结构化排盘和基础摘要。
            </p>
          </div>
        </section>
      </div>
    </main>
  );
}
