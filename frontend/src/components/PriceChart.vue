<script setup lang="ts">
import { computed, ref } from 'vue'
import type { Market, Order } from '../types'
import { usd } from '../format'

const props = defineProps<{ market: Market | null; orders: Order[] }>()
const W = 760, H = 300, L = 64, R = 16, T = 16, B = 32
const hover = ref<number | null>(null)

const geo = computed(() => {
  const v = props.market?.velas ?? []
  if (v.length < 2) return null
  const vals = v.flatMap((x) => (x.sma ? [x.cierre, x.sma] : [x.cierre]))
  const min = Math.min(...vals) * 0.98, max = Math.max(...vals) * 1.02
  const x = (i: number) => L + (i / (v.length - 1)) * (W - L - R)
  const y = (p: number) => T + ((max - p) / (max - min)) * (H - T - B)
  const line = v.map((p, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(p.cierre).toFixed(1)}`).join(' ')
  const smaPts = v.map((p, i) => (p.sma ? `${x(i).toFixed(1)},${y(p.sma).toFixed(1)}` : '')).filter(Boolean)
  const ticks = Array.from({ length: 5 }, (_, k) => min + ((max - min) * k) / 4)
  const idx = new Map(v.map((p, i) => [p.fecha, i]))
  const marks = props.orders
    .filter((o) => idx.has(o.candle_time))
    .map((o) => ({ o, i: idx.get(o.candle_time) as number }))
  const meses = v.map((p, i) => ({ p, i })).filter(({ p, i }) => i === 0 || p.fecha.slice(8) === '01')
  return { v, x, y, line, sma: smaPts.length ? `M${smaPts.join(' L')}` : '', ticks, marks, meses }
})

function onMove(e: MouseEvent) {
  const g = geo.value
  if (!g) return
  const svg = (e.currentTarget as SVGSVGElement).getBoundingClientRect()
  const px = ((e.clientX - svg.left) / svg.width) * W
  const i = Math.round(((px - L) / (W - L - R)) * (g.v.length - 1))
  hover.value = Math.max(0, Math.min(g.v.length - 1, i))
}
const h = computed(() => (geo.value && hover.value !== null ? geo.value.v[hover.value] : null))
</script>

<template>
  <section class="panel">
    <h2>Precio de BTC y decisiones del agente <span class="small muted">· últimos {{ market?.velas.length ?? 0 }} días en MEXC</span></h2>
    <div v-if="!geo" class="muted small">Cargando precios de MEXC…</div>
    <template v-else>
      <div class="legend small">
        <span><i class="sw price" /> Cierre diario</span>
        <span><i class="sw sma" /> Promedio de {{ market?.sma_ventana }} días (filtro de tendencia)</span>
        <span><i class="tri up" /> Compra del agente</span>
        <span><i class="tri down" /> Venta del agente</span>
      </div>
      <svg :viewBox="`0 0 ${W} ${H}`" role="img" aria-label="Precio de BTC con su promedio y las operaciones del agente" @mousemove="onMove" @mouseleave="hover = null">
        <g v-for="t in geo.ticks" :key="t">
          <line :x1="L" :x2="W - R" :y1="geo.y(t)" :y2="geo.y(t)" class="grid" />
          <text :x="L - 8" :y="geo.y(t) + 4" text-anchor="end" class="axis">{{ usd(t, 0) }}</text>
        </g>
        <text v-for="m in geo.meses" :key="m.p.fecha" :x="geo.x(m.i)" :y="H - 10" text-anchor="middle" class="axis">{{ m.p.fecha.slice(0, 7) }}</text>
        <path :d="geo.sma" class="sma" />
        <path :d="geo.line" class="price" />
        <g v-for="m in geo.marks" :key="m.o.id">
          <path v-if="m.o.side === 'BUY'" :d="`M${geo.x(m.i)} ${geo.y(m.o.price) + 6}l7 12h-14z`" class="buy"><title>Compra {{ m.o.candle_time }} a {{ usd(m.o.price) }}</title></path>
          <path v-else :d="`M${geo.x(m.i)} ${geo.y(m.o.price) - 6}l7 -12h-14z`" class="sell"><title>Venta {{ m.o.candle_time }} a {{ usd(m.o.price) }}</title></path>
        </g>
        <g v-if="h && hover !== null">
          <line :x1="geo.x(hover)" :x2="geo.x(hover)" :y1="T" :y2="H - B" class="cross" />
          <circle :cx="geo.x(hover)" :cy="geo.y(h.cierre)" r="4" class="dotp" />
        </g>
      </svg>
      <div class="readout small">
        <template v-if="h">
          <b>{{ h.fecha }}</b> · cierre {{ usd(h.cierre) }}
          <template v-if="h.sma"> · promedio {{ usd(h.sma) }} · precio {{ h.cierre > h.sma ? 'ARRIBA' : 'ABAJO' }} del promedio</template>
        </template>
        <span v-else class="muted">Pasa el cursor sobre la gráfica para ver cada día. Cuando el precio está abajo de la línea punteada, el agente no compra.</span>
      </div>
    </template>
  </section>
</template>

<style scoped>
svg { width: 100%; height: auto; display: block; cursor: crosshair; }
.grid { stroke: var(--line); }
.axis { fill: var(--muted); font-size: 11px; }
.price { fill: none; stroke: var(--accent); stroke-width: 2; vector-effect: non-scaling-stroke; }
.sma { fill: none; stroke: var(--muted); stroke-width: 1.5; stroke-dasharray: 5 4; vector-effect: non-scaling-stroke; }
.buy { fill: var(--buy); }
.sell { fill: var(--sell); }
.cross { stroke: var(--muted); stroke-dasharray: 3 3; }
.dotp { fill: var(--accent); }
.legend { display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 6px; color: var(--muted); }
.sw { display: inline-block; width: 18px; height: 0; vertical-align: middle; margin-right: 4px; }
.sw.price { border-top: 2px solid var(--accent); }
.sw.sma { border-top: 2px dashed var(--muted); }
.tri { display: inline-block; width: 0; height: 0; vertical-align: middle; margin-right: 4px; border-left: 6px solid transparent; border-right: 6px solid transparent; }
.tri.up { border-bottom: 10px solid var(--buy); }
.tri.down { border-top: 10px solid var(--sell); }
.readout { min-height: 20px; margin-top: 6px; }
</style>
