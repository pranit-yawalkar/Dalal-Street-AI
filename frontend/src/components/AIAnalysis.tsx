import type { AI, Breadth } from '../api'

const biasColor: Record<string, string> = {
  BULLISH: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/40',
  BEARISH: 'bg-rose-500/15 text-rose-400 border-rose-500/40',
  NEUTRAL: 'bg-amber-500/15 text-amber-400 border-amber-500/40',
}

export default function AIAnalysis({ ai, breadth }: { ai: AI; breadth: Breadth }) {
  const total = Math.max(breadth.advancers + breadth.decliners + breadth.unchanged, 1)
  const advW = (breadth.advancers / total) * 100
  const decW = (breadth.decliners / total) * 100
  return (
    <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-5">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-zinc-400">AI Daily Analysis</h2>
        <div className="flex items-center gap-2">
          <span className={`rounded-full border px-3 py-0.5 text-xs font-bold ${biasColor[ai.bias] ?? biasColor.NEUTRAL}`}>
            {ai.bias}
          </span>
          <span className="rounded-full border border-zinc-700 px-2.5 py-0.5 text-[10px] text-zinc-400">
            {ai.regime} · {ai.source}
          </span>
        </div>
      </div>

      <p className="mt-3 text-sm leading-relaxed text-zinc-200">{ai.summary}</p>

      <ul className="mt-3 space-y-1.5">
        {ai.key_points.map((p, i) => (
          <li key={i} className="flex gap-2 text-sm text-zinc-300">
            <span className="text-zinc-600">•</span>{p}
          </li>
        ))}
      </ul>

      <div className="mt-4 rounded-lg border border-sky-500/30 bg-sky-500/10 p-3 text-sm text-sky-200">
        <span className="font-semibold">Plan: </span>{ai.trading_plan}
      </div>

      <div className="mt-4">
        <div className="mb-1 flex justify-between text-[11px] text-zinc-400">
          <span>Advancers {breadth.advancers}</span>
          <span>{breadth.pct_above_ema20}% above 20-EMA</span>
          <span>Decliners {breadth.decliners}</span>
        </div>
        <div className="flex h-2 overflow-hidden rounded-full bg-zinc-800">
          <div className="bg-emerald-500" style={{ width: `${advW}%` }} />
          <div className="bg-rose-500" style={{ width: `${decW}%` }} />
        </div>
      </div>

      <div className="mt-4 grid grid-cols-2 gap-4 text-xs">
        <div>
          <div className="mb-1 font-semibold text-emerald-400">Top Gainers</div>
          {breadth.top_gainers.map(m => (
            <div key={m.symbol} className="flex justify-between py-0.5 text-zinc-300">
              <span>{m.symbol}</span>
              <span className="tabular-nums text-emerald-400">+{m.change_pct}%</span>
            </div>
          ))}
        </div>
        <div>
          <div className="mb-1 font-semibold text-rose-400">Top Losers</div>
          {breadth.top_losers.map(m => (
            <div key={m.symbol} className="flex justify-between py-0.5 text-zinc-300">
              <span>{m.symbol}</span>
              <span className="tabular-nums text-rose-400">{m.change_pct}%</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
