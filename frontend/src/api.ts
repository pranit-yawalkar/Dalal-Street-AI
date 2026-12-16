export interface IndexSnap {
  price: number
  change: number
  change_pct: number
  day_high: number
  day_low: number
  prev_close: number
}

export interface IndicesResp {
  indian: Record<string, IndexSnap>
  global: Record<string, IndexSnap>
}

export interface Trade {
  side: string
  entry: number
  stop_loss: number
  target_1: number
  target_2: number
  risk_per_share: number
  risk_reward: number
  qty: number
  position_value: number
  max_loss: number
  atr: number
  atr_pct: number
  supply_zone: number | null
  supports: number[]
  resistances: number[]
  exit_time: string
}

export interface Suggestion {
  symbol: string
  name: string
  sector: string
  price: number
  change_pct: number
  setup: string
  setup_label: string
  side: string
  trigger: number
  intraday_only: boolean
  risk_note?: string
  score: number
  metrics: { rsi?: number; adx?: number | null; rel_vol?: number | null; atr_pct?: number }
  levels: Record<string, number>
  trade: Trade
}

export interface Mover { symbol: string; name: string; change_pct: number; price: number }

export interface Breadth {
  advancers: number
  decliners: number
  unchanged: number
  pct_above_ema20: number
  top_gainers: Mover[]
  top_losers: Mover[]
}

export interface AI {
  bias: string
  regime: string
  summary: string
  key_points: string[]
  trading_plan: string
  source: string
}

export interface AnalysisResp {
  ai: AI
  indices: IndicesResp
  breadth: Breadth
  suggestions: Suggestion[]
  asof: string
}

export interface OhlcPoint { time: number; value?: number; open?: number; high?: number; low?: number; close?: number; color?: string }

export interface ChartData {
  candles: { time: number; open: number; high: number; low: number; close: number }[]
  volume: OhlcPoint[]
  ema20: OhlcPoint[]
  ema50: OhlcPoint[]
  vwap: OhlcPoint[]
  rsi: OhlcPoint[]
}

export interface StockDetail {
  symbol: string
  name: string
  price: number
  metrics: Record<string, number | null>
  levels: Record<string, number>
  sr: { support: number[]; resistance: number[] }
}

const BASE = (import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '')

async function j<T>(res: Response): Promise<T> {
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`)
  return res.json()
}

export const api = {
  indices: () => fetch(`${BASE}/api/indices`).then(r => j<IndicesResp>(r)),
  analysis: (capital: number, riskPct: number, force = false) =>
    fetch(`${BASE}/api/analysis?capital=${capital}&risk_pct=${riskPct}&force=${force}`).then(r => j<AnalysisResp>(r)),
  stock: (s: string) => fetch(`${BASE}/api/stocks/${s}`).then(r => j<StockDetail>(r)),
  chart: (s: string, period = '3mo', interval = '1d') =>
    fetch(`${BASE}/api/stocks/${s}/chart?period=${period}&interval=${interval}`).then(r => j<ChartData>(r)),
}
