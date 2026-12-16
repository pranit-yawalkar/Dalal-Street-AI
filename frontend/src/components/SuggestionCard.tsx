import type { ReactNode } from 'react'
import type { Suggestion } from '../api'

function Row({ k, v, cls }: { k: string; v: ReactNode; cls?: string }) {
  return (
    <div className="flex justify-between py-1 text-sm">
      <span className="text-zinc-400">{k}</span>
      <span className={`tabular-nums font-medium ${cls ?? 'text-zinc-100'}`}>{v}</span>
    </div>
  )
}

export default function SuggestionCard({ s, selected, onClick }: {
  s: Suggestion; selected: boolean; onClick: () => void
}) {
  const t = s.trade
  const long = s.side === 'LONG'
  return (
    <button onClick={onClick}
      className={`w-full rounded-xl border p-4 text-left transition-colors ${
        selected ? 'border-sky-500/70 bg-zinc-900' : 'border-zinc-800 bg-zinc-900 hover:border-zinc-600'
      }`}>
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2">
            <span className="font-bold">{s.symbol}</span>
            <span className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
              long ? 'bg-emerald-500/15 text-emerald-400' : 'bg-rose-500/15 text-rose-400'}`}>
              {s.side}
            </span>
            {s.intraday_only && (
              <span className="rounded bg-amber-500/15 px-1.5 py-0.5 text-[10px] text-amber-400">
                INTRADAY ONLY
              </span>
            )}
          </div>
          <div className="mt-0.5 text-xs text-zinc-400">{s.name} · {s.sector}</div>
        </div>
        <div className="text-right">
          <div className={`text-xs font-bold ${
            s.score >= 80 ? 'text-emerald-400' : s.score >= 60 ? 'text-amber-400' : 'text-zinc-400'}`}>
            {s.score}/100
          </div>
          <div className="text-[10px] text-zinc-500">setup score</div>
        </div>
      </div>

      <div className="mt-1 text-xs text-sky-300">{s.setup_label}</div>
      {s.risk_note && <div className="mt-1 text-[11px] text-amber-400">⚠ {s.risk_note}</div>}

      <div className="mt-2 grid grid-cols-2 gap-x-6">
        <div>
          <Row k="Entry trigger" v={`₹${t.entry.toLocaleString('en-IN')}`} cls="text-sky-300" />
          <Row k="Stop loss" v={`₹${t.stop_loss.toLocaleString('en-IN')}`} cls="text-rose-400" />
          <Row k="Target 1" v={`₹${t.target_1.toLocaleString('en-IN')}`} cls="text-emerald-400" />
          <Row k="Target 2" v={`₹${t.target_2.toLocaleString('en-IN')}`} cls="text-emerald-400" />
        </div>
        <div>
          <Row k="R : R" v={`1 : ${t.risk_reward}`} />
          <Row k="Qty" v={t.qty} />
          <Row k="Max loss" v={`₹${t.max_loss.toLocaleString('en-IN')}`} cls="text-rose-400" />
          <Row k="Position" v={`₹${t.position_value.toLocaleString('en-IN')}`} />
        </div>
      </div>

      <div className="mt-2 flex flex-wrap gap-2 text-[10px] text-zinc-400">
        <span className="rounded bg-zinc-800 px-1.5 py-0.5">RSI {s.metrics.rsi}</span>
        {s.metrics.adx != null && <span className="rounded bg-zinc-800 px-1.5 py-0.5">ADX {s.metrics.adx}</span>}
        {s.metrics.rel_vol != null && <span className="rounded bg-zinc-800 px-1.5 py-0.5">Vol ×{s.metrics.rel_vol}</span>}
        <span className="rounded bg-zinc-800 px-1.5 py-0.5">ATR {s.metrics.atr_pct}%</span>
        <span className="rounded bg-zinc-800 px-1.5 py-0.5">LTP ₹{s.price.toLocaleString('en-IN')}</span>
      </div>

      {(t.supports.length > 0 || t.resistances.length > 0) && (
        <div className="mt-2 text-[11px] text-zinc-500">
          {t.resistances.length > 0 && <>R: {t.resistances.map(r => `₹${r.toLocaleString('en-IN')}`).join(' · ')} </>}
          {t.supports.length > 0 && <> &nbsp;S: {t.supports.map(r => `₹${r.toLocaleString('en-IN')}`).join(' · ')}</>}
        </div>
      )}
    </button>
  )
}
