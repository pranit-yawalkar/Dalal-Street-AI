import { useCallback, useEffect, useState } from 'react'
import { api, type AnalysisResp, type ChartData, type Suggestion } from './api'
import MarketOverview from './components/MarketOverview'
import AIAnalysis from './components/AIAnalysis'
import SuggestionCard from './components/SuggestionCard'
import StockChart from './components/StockChart'

export default function App() {
  const [capital, setCapital] = useState(100000)
  const [riskPct, setRiskPct] = useState(0.5)
  const [data, setData] = useState<AnalysisResp | null>(null)
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState<Suggestion | null>(null)
  const [chart, setChart] = useState<ChartData | null>(null)
  const [intraday, setIntraday] = useState(false)
  const [error, setError] = useState('')

  const load = useCallback(async (force = false, cap = capital, risk = riskPct) => {
    setLoading(true)
    setError('')
    try {
      setData(await api.analysis(cap, risk, force))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'failed to load')
    } finally {
      setLoading(false)
    }
  }, [capital, riskPct])

  useEffect(() => { load() }, []) // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!selected) return
    setChart(null)
    api.chart(selected.symbol, intraday ? '5d' : '3mo', intraday ? '15m' : '1d')
      .then(setChart)
      .catch(() => setChart(null))
  }, [selected, intraday])

  return (
    <div className="mx-auto max-w-[1400px] px-4 py-5">
      <header className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold">NSE AI Day Trader</h1>
          <p className="text-xs text-zinc-500">
            Liquid large-cap scan · entries/stops from ATR + structure · data ~15min delayed
            {data && <> · updated {data.asof}</>}
          </p>
        </div>
        <div className="flex items-center gap-2 text-sm">
          <label className="text-xs text-zinc-400">Capital ₹
            <input type="number" value={capital} min={1000}
              onChange={e => setCapital(+e.target.value)}
              className="ml-1 w-24 rounded border border-zinc-700 bg-zinc-900 px-2 py-1 text-right tabular-nums" />
          </label>
          <label className="text-xs text-zinc-400">Risk %
            <input type="number" value={riskPct} min={0.1} max={5} step={0.1}
              onChange={e => setRiskPct(+e.target.value)}
              className="ml-1 w-14 rounded border border-zinc-700 bg-zinc-900 px-2 py-1 text-right tabular-nums" />
          </label>
          <button onClick={() => load(false)}
            className="rounded-lg bg-zinc-800 px-3 py-1.5 text-xs hover:bg-zinc-700">
            Apply size
          </button>
          <button onClick={() => load(true)} disabled={loading}
            className="rounded-lg bg-sky-600 px-3 py-1.5 text-xs font-semibold hover:bg-sky-500 disabled:opacity-50">
            {loading ? 'Scanning…' : 'Rescan'}
          </button>
        </div>
      </header>

      {error && <div className="mb-4 rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-300">{error}</div>}

      <MarketOverview indices={data?.indices ?? null} />

      <div className="mt-5 grid gap-5 lg:grid-cols-[minmax(340px,5fr)_7fr]">
        <div>
          {data ? (
            <AIAnalysis ai={data.ai} breadth={data.breadth} />
          ) : (
            <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-5 text-sm text-zinc-400">
              {loading ? 'Scanning ~110 liquid stocks & writing analysis — first run takes ~30s…' : 'No data yet.'}
            </div>
          )}
        </div>

        <div>
          <div className="mb-2 flex items-center justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wide text-zinc-400">
              Today's Suggestions {data && <span className="text-zinc-600">({data.suggestions.length})</span>}
            </h2>
          </div>
          <div className="grid gap-3 xl:grid-cols-2">
            {data?.suggestions.map(s => (
              <SuggestionCard key={s.symbol + s.setup} s={s}
                selected={selected?.symbol === s.symbol}
                onClick={() => setSelected(s)} />
            ))}
            {data && data.suggestions.length === 0 && (
              <div className="col-span-2 rounded-xl border border-zinc-800 bg-zinc-900 p-6 text-sm text-zinc-400">
                No clean setups today — staying out is a position too.
              </div>
            )}
          </div>
        </div>
      </div>

      {selected && (
        <div className="mt-5">
          <div className="mb-2 flex items-center gap-2">
            <button onClick={() => setIntraday(false)}
              className={`rounded-lg px-3 py-1 text-xs ${!intraday ? 'bg-sky-600 font-semibold' : 'bg-zinc-800'}`}>
              Daily 3M
            </button>
            <button onClick={() => setIntraday(true)}
              className={`rounded-lg px-3 py-1 text-xs ${intraday ? 'bg-sky-600 font-semibold' : 'bg-zinc-800'}`}>
              15min 5D
            </button>
          </div>
          <StockChart symbol={selected.symbol} data={chart} suggestion={selected} intraday={intraday} />
        </div>
      )}

      <footer className="mt-8 border-t border-zinc-800 pt-3 text-[11px] leading-relaxed text-zinc-500">
        Suggestions are computed from technical setups + AI narration — for personal research only,
        not investment advice. Intraday positions must be squared off by 15:15 IST. Markets carry
        risk of loss; size positions so a stopped trade costs ≤ {riskPct}% of capital.
      </footer>
    </div>
  )
}
