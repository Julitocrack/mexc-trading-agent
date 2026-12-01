<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import type { Status, Ticker } from '../types'
import { pct, usd } from '../format'

const props = defineProps<{ s: Status; ticker: Ticker | null; signalBuy: boolean }>()

const now = ref(Date.now())
let t: number | undefined
onMounted(() => (t = window.setInterval(() => (now.value = Date.now()), 1000)))
onUnmounted(() => window.clearInterval(t))

// La vela diaria cierra a las 00:00 UTC; el ciclo la procesa en los minutos siguientes.
const countdown = computed(() => {
  const d = new Date(now.value)
  const next = Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate() + 1)
  const ms = next - now.value
  const h = Math.floor(ms / 3_600_000), m = Math.floor((ms % 3_600_000) / 60_000), sec = Math.floor((ms % 60_000) / 1000)
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')}`
})
const nextLocal = computed(() => {
  const d = new Date(now.value)
  return new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate() + 1)).toLocaleTimeString('es-MX', { hour: '2-digit', minute: '2-digit' })
})

const live = computed(() => props.ticker?.price ?? props.s.portfolio.price ?? null)
const equityLive = computed(() => {
  const p = props.s.portfolio
  return live.value ? p.cash + p.qty * live.value : p.equity
})
const ret = computed(() => equityLive.value / props.s.portfolio.initial_cash - 1)
const inPosition = computed(() => props.s.portfolio.qty > 0)

const headline = computed(() => {
  const st = props.s.agent.status
  if (st === 'STOPPED') return 'El agente está detenido: no tomará decisiones hasta que lo inicies.'
  if (st === 'HALTED') return 'El agente se bloqueó por un límite de riesgo: revisa la bitácora antes de reanudar.'
  if (st === 'PAUSED') return 'El agente está en pausa. Si fue por una caída de MEXC u Ollama, se reanudará solo.'
  return inPosition.value
    ? `El agente tiene ${props.s.portfolio.qty.toFixed(6)} BTC y vigila el mercado.`
    : 'El agente está en efectivo, protegido, y vigila el mercado.'
})
const nextPlan = computed(() => {
  if (props.s.agent.status !== 'RUNNING') return ''
  if (props.signalBuy) return inPosition.value ? 'Con los datos de hoy, mantendría la posición.' : 'Con los datos de hoy, compraría.'
  return inPosition.value ? 'Con los datos de hoy, vendería para pasar a efectivo.' : 'Con los datos de hoy, seguiría en efectivo.'
})
</script>

<template>
  <section class="hero panel">
    <div class="main">
      <div class="state">
        <span :class="['dot', `dot-${s.agent.status}`]" />
        <span class="small muted">{{ s.agent.status === 'RUNNING' ? 'En ejecución' : s.agent.status === 'PAUSED' ? 'En pausa' : s.agent.status === 'STOPPED' ? 'Detenido' : 'Bloqueado' }}</span>
      </div>
      <h2 class="headline">{{ headline }}</h2>
      <p class="plan">{{ nextPlan }} <span class="muted">(la decisión real se toma al cierre de la vela)</span></p>
    </div>
    <div class="kpis">
      <div class="kpi">
        <div class="label">BTC en vivo</div>
        <div class="value">{{ live ? usd(live) : '—' }}</div>
        <div class="small muted">precio de MEXC · cada 10 s</div>
      </div>
      <div class="kpi">
        <div class="label">Patrimonio</div>
        <div class="value">{{ usd(equityLive) }}</div>
        <div :class="['small', ret >= 0 ? 'act-BUY' : 'act-SELL']">{{ pct(ret) }} desde 50,000 USDT</div>
      </div>
      <div class="kpi">
        <div class="label">Próxima decisión</div>
        <div class="value mono">{{ countdown }}</div>
        <div class="small muted">al cierre de la vela · {{ nextLocal }} (tu hora)</div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.hero { display: grid; grid-template-columns: 1.3fr 2fr; gap: 20px; align-items: center; }
@media (max-width: 860px) { .hero { grid-template-columns: 1fr; } }
.state { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }
.dot { width: 10px; height: 10px; border-radius: 50%; background: var(--muted); }
.dot-RUNNING { background: var(--ok); box-shadow: 0 0 0 0 color-mix(in srgb, var(--ok) 60%, transparent); animation: pulse 1.8s infinite; }
.dot-PAUSED, .dot-HALTED { background: var(--warn); }
.dot-STOPPED { background: var(--error); }
@keyframes pulse { 0% { box-shadow: 0 0 0 0 color-mix(in srgb, var(--ok) 55%, transparent); } 70% { box-shadow: 0 0 0 10px transparent; } 100% { box-shadow: 0 0 0 0 transparent; } }
.headline { font-size: 18px; line-height: 1.35; margin: 0; }
.plan { margin: 8px 0 0; }
.kpis { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
@media (max-width: 560px) { .kpis { grid-template-columns: 1fr; } }
.kpi { background: var(--bg); border-radius: 10px; padding: 12px; }
.label { font-size: 12px; color: var(--muted); }
.value { font-size: 22px; font-weight: 600; font-variant-numeric: tabular-nums; transition: color 0.3s; }
.mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
</style>
