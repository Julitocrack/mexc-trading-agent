<script setup lang="ts">
import type { Decision, Order } from '../types'
import { actionLabel, pct, time, usd } from '../format'

const props = defineProps<{ rows: Decision[]; orders: Order[] }>()
const ordenDe = (d: Decision) => props.orders.find((o) => o.candle_time === d.candle_time)
const icono: Record<string, string> = { BUY: '▲', SELL: '▼', HOLD: '■', LIQUIDATE: '▼', INVALID: '!' }
</script>

<template>
  <section class="panel">
    <h2>Historial de decisiones en vivo</h2>
    <p v-if="!rows.length" class="muted small">Todavía no hay decisiones.</p>
    <ol class="tl">
      <li v-for="d in rows" :key="d.id">
        <span :class="['ico', `act-${d.final_action}`]">{{ icono[d.final_action] ?? '•' }}</span>
        <div class="body">
          <div class="head">
            <b :class="`act-${d.final_action}`">{{ actionLabel[d.final_action] ?? d.final_action }}</b>
            <span class="small muted">vela {{ d.candle_time }} · {{ time(d.created_at) }}</span>
          </div>
          <div class="small">
            BTC cerró en {{ usd(d.close) }}<template v-if="d.forecast !== null">; la IA pronosticó {{ pct(d.forecast, 3) }} para el día siguiente</template>.
            <template v-if="ordenDe(d)"> Orden Paper: {{ ordenDe(d)!.side === 'BUY' ? 'compra' : 'venta' }} de {{ ordenDe(d)!.qty.toFixed(6) }} BTC a {{ usd(ordenDe(d)!.price) }}<template v-if="ordenDe(d)!.realized_pnl !== null"> ({{ ordenDe(d)!.realized_pnl! >= 0 ? '+' : '' }}{{ usd(ordenDe(d)!.realized_pnl) }} USDT)</template>.</template>
          </div>
          <div v-if="d.explicacion" class="exp small">{{ d.explicacion }}</div>
          <div v-if="d.justification" class="why small">LLM: “{{ d.justification }}”</div>
          <div v-if="d.rejected" class="small lvl-warning">Riesgo: {{ d.reject_reason }}</div>
        </div>
      </li>
    </ol>
  </section>
</template>

<style scoped>
.tl { list-style: none; margin: 0; padding: 0; display: grid; gap: 4px; }
.tl li { display: grid; grid-template-columns: 28px 1fr; gap: 10px; padding: 10px 0; border-bottom: 1px solid var(--line); }
.tl li:last-child { border-bottom: 0; }
.ico { width: 26px; height: 26px; border-radius: 50%; display: grid; place-items: center; background: var(--bg); font-size: 12px; }
.head { display: flex; gap: 10px; align-items: baseline; flex-wrap: wrap; }
.exp { margin-top: 6px; padding: 8px 10px; border-radius: 8px; background: var(--bg); }
.why { margin-top: 4px; color: var(--muted); font-style: italic; }
</style>
