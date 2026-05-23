"use client";

import Link from "next/link";
import { ArrowRight, Sparkles, Star, Wallet } from "lucide-react";

const highlights = [
  "只保留印度星盘，不再混入塔罗、问事、内容库和工具中心。",
  "先免费生成结构化命盘，再决定是否升级 AI 深度解盘。",
  "排盘使用 jyotishganit，解盘约束来自本地 vedic-astro-skills。",
];

const flow = [
  {
    step: "01",
    title: "填写出生信息",
    body: "输入姓名、日期、时间、出生地、经纬度和时区，直接生成可核对的印度星盘。",
  },
  {
    step: "02",
    title: "查看命盘结构",
    body: "先看 Lagna、十二宫、九大行星、Panchanga 和大运，确认基础结构没有问题。",
  },
  {
    step: "03",
    title: "升级 AI 深度解盘",
    body: "进入整体、事业或感情三个阅读焦点，作为付费升级的主产品。",
  },
];

const plans = [
  {
    name: "基础排盘",
    price: "免费",
    detail: "生成 D1、Panchanga、大运与分盘摘要，适合先确认盘面。",
  },
  {
    name: "AI 深度解盘",
    price: "¥39",
    detail: "整体、事业、感情三条深读线，适合作为核心付费产品。",
  },
];

export default function Home() {
  return (
    <main className="min-h-screen">
      <section className="relative overflow-hidden px-4 pb-16 pt-8 md:px-8 md:pb-20">
        <div className="luxury-grid absolute inset-0 opacity-60" />
        <div className="hero-orbit left-[8%] top-20 h-40 w-40" />
        <div className="hero-orbit right-[10%] top-16 h-64 w-64" />
        <div className="hero-orbit bottom-8 left-1/2 h-72 w-72 -translate-x-1/2" />

        <div className="relative mx-auto max-w-6xl">
          <header className="flex items-center justify-between gap-4 py-4">
            <div>
              <p className="text-xs uppercase tracking-[0.24em] text-[#A16207]">
                Vedic Light
              </p>
              <p className="mt-2 text-sm text-black/58">
                轻量版印度星盘排盘与 AI 解盘产品
              </p>
            </div>
            <nav className="flex items-center gap-2">
              <Link
                className="focus-ring rounded-full border border-black/10 bg-white/70 px-4 py-2 text-sm font-medium text-black/70 soft-rise"
                href="/pricing"
              >
                付费方案
              </Link>
              <Link
                className="focus-ring rounded-full bg-[#1C1917] px-4 py-2 text-sm font-medium text-white soft-rise"
                href="/natal"
              >
                立即排盘
              </Link>
            </nav>
          </header>

          <div className="mt-10 grid gap-8 lg:grid-cols-[1.15fr_0.85fr]">
            <div className="max-w-3xl">
              <p className="inline-flex items-center gap-2 rounded-full border border-[#A16207]/20 bg-[#A16207]/8 px-3 py-1 text-sm font-medium text-[#A16207]">
                <Sparkles aria-hidden="true" className="h-4 w-4" />
                单一产品，单一转化路径
              </p>
              <h1 className="mt-6 text-5xl leading-[0.95] text-[#0C0A09] md:text-7xl">
                只做
                <br />
                印度星盘
              </h1>
              <p className="mt-6 max-w-2xl text-lg leading-8 text-black/68">
                这个版本不再试图做命理平台，而是回到一个更锋利的产品形态：让用户快速生成吠陀命盘，确认结构，再为
                AI 深度解盘付费。
              </p>

              <div className="mt-8 flex flex-wrap gap-3">
                <Link
                  className="focus-ring inline-flex h-12 items-center gap-2 rounded-full bg-[#A16207] px-6 text-sm font-semibold text-white soft-rise"
                  href="/natal"
                >
                  去生成印度星盘
                  <ArrowRight aria-hidden="true" className="h-4 w-4" />
                </Link>
                <Link
                  className="focus-ring inline-flex h-12 items-center rounded-full border border-black/10 bg-white/70 px-6 text-sm font-semibold text-black/72 soft-rise"
                  href="/pricing"
                >
                  看 AI 付费方案
                </Link>
              </div>
            </div>

            <div className="glass-panel rounded-[32px] p-6 md:p-8">
              <div className="flex items-center justify-between gap-4">
                <div>
                  <p className="text-xs uppercase tracking-[0.22em] text-[#A16207]">
                    Product Focus
                  </p>
                  <h2 className="mt-3 text-3xl text-[#0C0A09]">轻，不等于薄</h2>
                </div>
                <Star aria-hidden="true" className="h-6 w-6 text-[#A16207]" />
              </div>
              <div className="mt-6 grid gap-3">
                {highlights.map((item) => (
                  <div
                    className="rounded-2xl border border-black/8 bg-white/70 px-4 py-4 text-sm leading-7 text-black/72"
                    key={item}
                  >
                    {item}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-14 md:px-8">
        <div className="grid gap-5 md:grid-cols-3">
          {flow.map((item) => (
            <article
              className="glass-panel soft-rise rounded-[28px] p-6"
              key={item.step}
            >
              <p className="text-xs uppercase tracking-[0.24em] text-[#A16207]">
                {item.step}
              </p>
              <h2 className="mt-4 text-3xl text-[#0C0A09]">{item.title}</h2>
              <p className="mt-4 text-sm leading-7 text-black/68">
                {item.body}
              </p>
            </article>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 pb-20 md:px-8">
        <div className="glass-panel rounded-[36px] p-6 md:p-10">
          <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
            <div>
              <p className="text-xs uppercase tracking-[0.24em] text-[#A16207]">
                Monetization
              </p>
              <h2 className="mt-3 text-4xl text-[#0C0A09]">
                AI 付费能力保留为核心商业层
              </h2>
              <p className="mt-4 max-w-2xl text-sm leading-7 text-black/68">
                免费层只解决“盘能不能先出来”，付费层解决“这张盘到底怎么读、怎么用、现在该怎么做”。
              </p>
            </div>
            <Link
              className="focus-ring inline-flex h-12 items-center gap-2 rounded-full bg-[#1C1917] px-6 text-sm font-semibold text-white soft-rise"
              href="/pricing"
            >
              <Wallet aria-hidden="true" className="h-4 w-4" />
              查看价格与升级路径
            </Link>
          </div>

          <div className="mt-8 grid gap-4 md:grid-cols-2">
            {plans.map((plan) => (
              <article
                className="rounded-[28px] border border-black/8 bg-white/72 p-6"
                key={plan.name}
              >
                <p className="text-sm font-medium uppercase tracking-[0.14em] text-[#A16207]">
                  {plan.name}
                </p>
                <p className="mt-4 text-4xl text-[#0C0A09]">{plan.price}</p>
                <p className="mt-4 text-sm leading-7 text-black/68">
                  {plan.detail}
                </p>
              </article>
            ))}
          </div>
        </div>
      </section>
    </main>
  );
}
