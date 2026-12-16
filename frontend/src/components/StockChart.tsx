import { useEffect, useRef } from 'react'
import {
  createChart, CandlestickSeries, HistogramSeries, LineSeries,
  type IChartApi, type UTCTimestamp,
} from 'lightweight-charts'
import type { ChartData, Suggestion } from '../api'

export default function StockChart({ symbol, data, suggestion, intraday }: {
  symbol: string
  data: ChartData | null
  suggestion?: Suggestion
  intraday: boolean
}) {
  const ref = useRef<HTMLDivElement>(null)
  const chartRef = useRef<IChartApi | null>(null)

  useEffect(() => {
    if (!ref.current || !data) return
    chartRef.current?.remove()
    const chart = createChart(ref.current, {
      layout: { background: { color: '#09090b' }, textColor: '#a1a1aa' },
      grid: { vertLines: { color: '#18181b' }, horzLines: { color: '#18181b' } },
      width: ref.current.clientWidth,
      height: 430,
      timeScale: { timeVisible: intraday, borderColor: '#27272a' },
      rightPriceScale: { borderColor: '#27272a' },
    })
    chartRef.current = chart

    const candles = chart.addSeries(CandlestickSeries, {
      upColor: '#26a69a', downColor: '#ef5350',
      wickUpColor: '#26a69a', wickDownColor: '#ef5350', borderVisible: false,
    })
    candles.setData(data.candles.map(c => ({ ...c, time: c.time as UTCTimestamp })))

    const vol = chart.addSeries(HistogramSeries, {
      priceFormat: { type: 'volume' }, priceScaleId: 'vol',
    })
    vol.setData(data.volume.map(v => ({ time: v.time as UTCTimestamp, value: v.value!, color: v.color })))
    chart.priceScale('vol').applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } })

    if (data.ema20.length) {
      chart.addSeries(LineSeries, { color: '#f59e0b', lineWidth: 1, priceLineVisible: false, lastValueVisible: false })
        .setData(data.ema20.map(p => ({ time: p.time as UTCTimestamp, value: p.value! })))
    }
    if (data.ema50.length) {
      chart.addSeries(LineSeries, { color: '#38bdf8', lineWidth: 1, priceLineVisible: false, lastValueVisible: false })
        .setData(data.ema50.map(p => ({ time: p.time as UTCTimestamp, value: p.value! })))
    }
    if (data.vwap.length) {
      chart.addSeries(LineSeries, { color: '#c084fc', lineWidth: 1, lineStyle: 2, priceLineVisible: false, lastValueVisible: false })
        .setData(data.vwap.map(p => ({ time: p.time as UTCTimestamp, value: p.value! })))
    }

    if (data.rsi.length) {
      const rsi = chart.addSeries(LineSeries, { color: '#e879f9', lineWidth: 1, priceLineVisible: false }, 1)
      rsi.setData(data.rsi.map(p => ({ time: p.time as UTCTimestamp, value: p.value! })))
      rsi.createPriceLine({ price: 70, color: '#ef535066', lineWidth: 1, lineStyle: 2, title: '70' })
      rsi.createPriceLine({ price: 30, color: '#26a69a66', lineWidth: 1, lineStyle: 2, title: '30' })
    }

    // trade levels on the chart
    if (suggestion) {
      const t = suggestion.trade
      candles.createPriceLine({ price: t.entry, color: '#38bdf8', lineWidth: 1, lineStyle: 0, title: `ENTRY ${t.entry}` })
      candles.createPriceLine({ price: t.stop_loss, color: '#ef5350', lineWidth: 1, lineStyle: 0, title: `SL ${t.stop_loss}` })
      candles.createPriceLine({ price: t.target_1, color: '#26a69a', lineWidth: 1, lineStyle: 2, title: `T1 ${t.target_1}` })
      candles.createPriceLine({ price: t.target_2, color: '#26a69a', lineWidth: 1, lineStyle: 2, title: `T2 ${t.target_2}` })
    }

    chart.timeScale().fitContent()
    const ro = new ResizeObserver(() => {
      if (ref.current) chart.applyOptions({ width: ref.current.clientWidth })
    })
    ro.observe(ref.current)
    return () => { ro.disconnect(); chart.remove(); chartRef.current = null }
  }, [data, suggestion, intraday])

  return (
    <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4">
      <div className="mb-2 flex items-center justify-between">
        <div className="text-sm font-semibold">{symbol}
          <span className="ml-3 text-xs font-normal text-zinc-500">EMA20 ● EMA50 ● {intraday ? 'VWAP ● ' : ''}RSI pane below</span>
        </div>
      </div>
      {data ? <div ref={ref} /> : <div className="flex h-[430px] items-center justify-center text-sm text-zinc-500">Loading chart…</div>}
    </div>
  )
}
