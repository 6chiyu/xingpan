import Link from "next/link";
import { ArrowLeft, Check, Sparkles } from "lucide-react";

const plans = [
  {
    name: "基础排盘",
    price: "免费",
    badge: "入口层",
    items: [
      "生成印度星盘",
      "查看十二宫 / 行星 / Panchanga / 大运",
      "适合先确认盘面是否准确",
    ],
  },
  {
    name: "AI 深度解盘",
    price: "¥39",
    badge: "主付费",
    items: [
      "整体、事业、感情三类深读",
      "本地 skill 约束 + DeepSeek 解盘",
      "适合作为单次核心付费产品",
    ],
  },
  {
    name: "AI 年度阅读",
    price: "¥99",
    badge: "高客单",
    items: [
      "适合做年度主题、阶段变化和重点窗口总结",
      "作为高客单补充层，而不是首页主入口",
      "可后续再接支付和报告导出",
    ],
  },
];

export default function PricingPage() {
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

        <section className="mt-6 glass-panel rounded-[36px] p-6 md:p-10">
          <p className="text-xs uppercase tracking-[0.24em] text-[#A16207]">
            Pricing
          </p>
          <h1 className="mt-4 text-5xl leading-[0.96] text-[#0C0A09] md:text-6xl">
            AI 付费功能只保留一条主线
          </h1>
          <p className="mt-5 max-w-3xl text-sm leading-8 text-black/66">
            轻量版不做复杂会员体系。更合理的做法是让用户先免费排盘，再决定是否为
            AI 深度解盘付费。
          </p>

          <div className="mt-8 grid gap-4 lg:grid-cols-3">
            {plans.map((plan, index) => (
              <article
                className={`rounded-[28px] border p-6 ${
                  index === 1
                    ? "border-[#A16207]/30 bg-[#1C1917] text-white"
                    : "border-black/8 bg-white/74 text-[#0C0A09]"
                }`}
                key={plan.name}
              >
                <p
                  className={`text-xs uppercase tracking-[0.18em] ${index === 1 ? "text-[#D6B66C]" : "text-[#A16207]"}`}
                >
                  {plan.badge}
                </p>
                <h2 className="mt-4 text-3xl">{plan.name}</h2>
                <p className="mt-4 text-4xl">{plan.price}</p>
                <div className="mt-6 grid gap-3">
                  {plan.items.map((item) => (
                    <div className="flex gap-3 text-sm leading-7" key={item}>
                      <Check
                        aria-hidden="true"
                        className={`mt-1 h-4 w-4 shrink-0 ${index === 1 ? "text-[#D6B66C]" : "text-[#A16207]"}`}
                      />
                      <span>{item}</span>
                    </div>
                  ))}
                </div>
              </article>
            ))}
          </div>

          <div className="mt-8 rounded-[28px] border border-black/8 bg-white/74 p-6">
            <div className="flex items-center gap-3">
              <Sparkles aria-hidden="true" className="h-5 w-5 text-[#A16207]" />
              <p className="text-sm font-medium text-black/70">产品建议</p>
            </div>
            <p className="mt-4 max-w-3xl text-sm leading-7 text-black/66">
              当前最值得卖的不是“更多频道”，而是“更深、更准、更有行动建议的印度星盘阅读”。所以首页只承接排盘，付费页只承接升级，不再分流到别的内容模块。
            </p>
            <Link
              className="focus-ring mt-6 inline-flex h-12 items-center rounded-full bg-[#A16207] px-6 text-sm font-semibold text-white"
              href="/natal"
            >
              去生成命盘并进入升级路径
            </Link>
          </div>
        </section>
      </div>
    </main>
  );
}
