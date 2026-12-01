<script setup lang="ts">
import { computed } from 'vue'
import type { Status } from '../types'
import { actionLabel, num, pct, usd } from '../format'

const props = defineProps<{ s: Status; signalBuy: boolean; trendUp: boolean }>()

const d = computed(() => props.s.data)
const delta = computed(() => props.s.strategy?.regla.delta ?? props.s.risk.signal_threshold)
const sma = computed(() => props.s.strategy?.regla.sma ?? null)
const forecastOk = computed(() => !!d.value && d.value.forecast > delta.value)
const last = computed(() => props.s.last_decision)

type Paso = { titulo: string; estado: 'ok' | 'no' | 'info'; valor: string; explica: string }
const pasos = computed<Paso[]>(() => [
  {
    titulo: '1. Datos de MEXC',
    estado: d.value && d.value.data_age_hours <= props.s.risk.max_data_age_hours ? 'ok' : 'no',
    valor: d.value ? `Vela ${d.value.candle_time} · ${usd(d.value.close)}` : 'Sin datos aún',
    explica: `Solo usa velas diarias ya cerradas, con menos de ${props.s.risk.max_data_age_hours} h de antigüedad.`,
  },
  {
    titulo: '2. Pronóstico de la IA (LSTM)',
    estado: forecastOk.value ? 'ok' : 'no',
    valor: d.value ? `${pct(d.value.forecast, 3)} vs umbral ${pct(delta.value, 3)}` : '—',
    explica: 'La red neuronal estima cuánto subirá BTC mañana. Debe superar el umbral δ.',
  },
  ...(sma.value
    ? [{
        titulo: `3. Filtro de tendencia (SMA${sma.value})`,
        estado: (props.trendUp ? 'ok' : 'no') as Paso['estado'],
        valor: d.value ? `Precio ${pct(d.value.indicators[`dist_sma${sma.value}`], 1)} vs su promedio de ${sma.value} días` : '—',
        explica: 'Solo compra si el precio está arriba de su promedio: evita comprar en caídas.',
      }]
    : []),
  {
    titulo: `${sma.value ? 4 : 3}. Propuesta del LLM local`,
    estado: 'info',
    valor: last.value ? `${actionLabel[last.value.proposed_action] ?? last.value.proposed_action} (vela ${last.value.candle_time})` : '—',
    explica: `${props.s.llm.model} lee los datos y propone comprar, mantener o vender con una justificación.`,
  },
  {
    titulo: `${sma.value ? 5 : 4}. Controles de riesgo`,
    estado: last.value && !last.value.rejected ? 'ok' : last.value ? 'no' : 'info',
    valor: last.value ? (last.value.rejected ? `Rechazada: ${last.value.reject_reason}` : 'Aprobada') : '—',
    explica: `Sin apalancamiento ni cortos, máx. ${num(props.s.risk.max_exposure_pct * 100, 0)}% invertido y pérdida diaria ≤ ${num(props.s.risk.max_daily_loss_pct * 100, 0)}%.`,
  },
  {
    titulo: `${sma.value ? 6 : 5}. Ejecución en Paper`,
    estado: 'info',
    valor: last.value ? `${actionLabel[last.value.final_action] ?? last.value.final_action}` : '—',
    explica: 'Compra o vende con dinero simulado al precio real de MEXC. Nunca envía órdenes reales.',
  },
])
</script>

<template>
  <section class="panel">
    <h2>Cómo decide el agente <span class="small muted">· con los datos de la última vela</span></h2>
    <ol class="steps">
      <li v-for="p in pasos" :key="p.titulo" :class="`st-${p.estado}`">
        <span class="badge">{{ p.estado === 'ok' ? '✓' : p.estado === 'no' ? '✕' : '•' }}</span>
        <div>
          <div class="t">{{ p.titulo }}</div>
          <div class="v">{{ p.valor }}</div>
          <div class="small muted">{{ p.explica }}</div>
        </div>
      </li>
    </ol>
    <div :class="['verdict', signalBuy ? 'buy' : 'cash']">
      Señal de hoy: <b>{{ signalBuy ? 'comprar / mantener' : 'efectivo' }}</b>
      <span class="small">— {{ signalBuy ? 'se cumplen todas las condiciones' : 'al menos una condición no se cumple, así que se protege el capital' }}</span>
    </div>
  </section>
</template>

<style scoped>
.steps { list-style: none; margin: 0; padding: 0; display: grid; gap: 10px; }
.steps li { display: grid; grid-template-columns: 28px 1fr; gap: 10px; align-items: start; padding: 8px 10px; border-radius: 10px; background: var(--bg); }
.badge { width: 24px; height: 24px; border-radius: 50%; display: grid; place-items: center; font-weight: 700; font-size: 13px; background: var(--chip); color: var(--muted); }
.st-ok .badge { background: color-mix(in srgb, var(--ok) 18%, transparent); color: var(--ok); }
.st-no .badge { background: color-mix(in srgb, var(--error) 15%, transparent); color: var(--error); }
.t { font-weight: 600; }
.v { font-variant-numeric: tabular-nums; }
.verdict { margin-top: 12px; padding: 10px 12px; border-radius: 10px; }
.verdict.buy { background: color-mix(in srgb, var(--ok) 14%, transparent); }
.verdict.cash { background: color-mix(in srgb, var(--accent) 12%, transparent); }
</style>
