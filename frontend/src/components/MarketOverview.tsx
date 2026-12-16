import type { IndicesResp, IndexSnap } from '../api'

function Card({ name, s }: { name: string; s: IndexSnap }) {
  const up = s.change_pct >= 0
  return (
    <div className="rounded-xl border border-zinc-800 bg-zinc-900 px-4 py-3 min-w-[150px]">
      <div className="text-xs text-zinc-400">{name}</div>
      <div className="text-lg font-semibold tabular-nums">{s.price.toLocaleString('en-IN')}</div>
      <div className={`text-sm tabular-nums ${up ? 'text-emerald-400' : 'text-rose-400'}`}>
        {up ? '▲' : '▼'} {Math.abs(s.change).toLocaleString('en-IN')} ({s.change_pct}%)
      </div>
      <div className="text-[10px] text-zinc-500 tabular-nums">
        H {s.day_high.toLocaleString('en-IN')} · L {s.day_low.toLocaleString('en-IN')}
      </div>
    </div>
  )
}

export default function MarketOverview({ indices }: { indices: IndicesResp | null }) {
  if (!indices) return null
  return (
    <section>
      <div className="flex flex-wrap gap-3">
        {Object.entries(indices.indian).map(([n, s]) => <Card key={n} name={n} s={s} />)}
      </div>
      <div className="mt-3 flex flex-wrap gap-3">
        {Object.entries(indices.global).map(([n, s]) => (
          <div key={n} className="rounded-lg border border-zinc-800/60 bg-zinc-900/50 px-3 py-1.5 text-xs tabular-nums">
            <span className="text-zinc-400">{n}</span>{' '}
            <span className={s.change_pct >= 0 ? 'text-emerald-400' : 'text-rose-400'}>
              {s.change_pct >= 0 ? '+' : ''}{s.change_pct}%
            </span>
          </div>
        ))}
      </div>
    </section>
  )
}
