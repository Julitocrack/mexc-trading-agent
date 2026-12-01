<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { api, apiKey, ApiError } from './api'
import type { Decision, EquityRow, EventRow, LlmHealth, Market, Order, Run, Status, Ticker } from './types'
import { time } from './format'
import KeyGate from './components/KeyGate.vue'
import StatusHero from './components/StatusHero.vue'
import DecisionPipeline from './components/DecisionPipeline.vue'
import AssistantChat from './components/AssistantChat.vue'
import PriceChart from './components/PriceChart.vue'
import EquityChart from './components/EquityChart.vue'
import DecisionTimeline from './components/DecisionTimeline.vue'
import ReplayPanel from './components/ReplayPanel.vue'
import RiskPanel from './components/RiskPanel.vue'

const authed = ref(false)
const status = ref<Status | null>(null)
const decisions = ref<Decision[]>([])
const orders = ref<Order[]>([])
const equity = ref<EquityRow[]>([])
const events = ref<EventRow[]>([])
const runs = ref<Run[]>([])
const market = ref<Market | null>(null)
const ticker = ref<Ticker | null>(null)
const llm = ref<LlmHealth | null>(null)
const llmError = ref('')
const message = ref<{ kind: 'ok' | 'error'; text: string } | null>(null)
const busy = ref(false)
const showAdvanced = ref(false)
const timers: number[] = []

const s = computed(() => status.value)
const agentStatus = computed(() => s.value?.agent.status ?? 'STOPPED')
const sma = computed(() => s.value?.strategy?.regla.sma ?? null)
const trendUp = computed(() => {
  const d = s.value?.data
  if (!d || !sma.value) return true
  const dist = d.indicators[`dist_sma${sma.value}`]
  return dist !== null && dist !== undefined && dist > 0
})
const signalBuy = computed(() => {
  const d = s.value?.data
  if (!d) return false
  const delta = s.value?.strategy?.regla.delta
  return (delta === null || delta === undefined || d.forecast > delta) && trendUp.value
})

function notify(kind: 'ok' | 'error', text: string) {
  message.value = { kind, text }
  window.setTimeout(() => (message.value = null), 6000)
}

async function refresh() {
  try {
    const [st, dec, ord, eq, ev, rn] = await Promise.all([api.status(), api.decisionsExplained(30), api.orders(), api.equity(), api.events(40), api.runs()])
    status.value = st; decisions.value = dec; orders.value = ord; equity.value = eq; events.value = ev; runs.value = rn
  } catch (e) {
    if (e instanceof ApiError && e.status === 401) logout()
    else notify('error', `Backend sin respuesta: ${(e as Error).message}`)
  }
}
async function refreshTicker() {
  try { ticker.value = await api.ticker() } catch { /* el precio en vivo es opcional; el panel sigue con el último */ }
}
async function refreshMarket() {
  try { market.value = await api.market(120) } catch (e) { notify('error', `No se pudieron cargar los precios: ${(e as Error).message}`) }
}
async function refreshLlm() {
  try { llm.value = await api.llmHealth(); llmError.value = '' } catch (e) { llm.value = null; llmError.value = (e as Error).message }
}

async function action(fn: () => Promise<unknown>, ok: string) {
  busy.value = true
  try {
    const r = (await fn()) as { message?: string; ok?: boolean }
    notify(r && r.ok === false ? 'error' : 'ok', r?.message ?? ok)
  } catch (e) {
    notify('error', (e as Error).message)
  } finally {
    busy.value = false
    await refresh()
  }
}

function logout() {
  apiKey.clear()
  authed.value = false
  timers.splice(0).forEach((t) => window.clearInterval(t))
}

function onAuthed() {
  authed.value = true
  refresh(); refreshTicker(); refreshMarket(); refreshLlm()
  timers.push(window.setInterval(refresh, 5000), window.setInterval(refreshTicker, 10000), window.setInterval(refreshMarket, 300000))
}

onMounted(async () => {
  if (apiKey.get()) {
    try { await api.status(); onAuthed() } catch { apiKey.clear() }
  }
})
onUnmounted(() => timers.forEach((t) => window.clearInterval(t)))
</script>

<template>
  <KeyGate v-if="!authed" @ok="onAuthed" />

  <div v-else-if="s" class="page">
    <header>
      <div>
        <h1>Agente de IA · {{ s.symbol }}</h1>
        <div class="small muted">v{{ s.version }} · {{ s.strategy?.version }} · modelo {{ s.model.version }} · LLM local {{ s.llm.model }}</div>
      </div>
      <div class="head-right">
        <span class="chip paper" title="Dinero simulado con precios reales de MEXC">PAPER · sin dinero real</span>
        <button class="small" @click="logout">Salir</button>
      </div>
    </header>

    <transition name="fade"><p v-if="message" :class="['banner', message.kind]">{{ message.text }}</p></transition>

    <StatusHero :s="s" :ticker="ticker" :signal-buy="signalBuy" />

    <section class="controls">
      <button class="primary" :disabled="busy || agentStatus === 'RUNNING'" @click="action(api.start, 'Agente iniciado')">▶ Iniciar</button>
      <button :disabled="busy || agentStatus !== 'RUNNING'" @click="action(api.pause, 'Agente en pausa')">⏸ Pausar</button>
      <button class="danger" :disabled="busy || agentStatus === 'STOPPED'" @click="action(api.stop, 'Agente detenido: órdenes bloqueadas')">■ Detener</button>
      <button :disabled="busy" @click="action(api.cycle, 'Ciclo ejecutado')">{{ busy ? 'Procesando…' : '↻ Revisar ahora' }}</button>
      <button class="danger" :disabled="busy || s.portfolio.qty <= 0" @click="action(api.liquidate, 'Posición liquidada')">Liquidar posición</button>
      <span class="small muted">Estado: {{ s.agent.reason }} ({{ time(s.agent.since) }})</span>
    </section>

    <div class="two">
      <DecisionPipeline :s="s" :signal-buy="signalBuy" :trend-up="trendUp" />
      <AssistantChat />
    </div>

    <PriceChart :market="market" :orders="orders" />

    <div class="two">
      <section class="panel">
        <h2>Patrimonio del agente <span class="small muted">· modo en vivo</span></h2>
        <EquityChart :rows="equity" :initial="s.portfolio.initial_cash" />
        <p class="small muted">Empieza con 50,000 USDT simulados. Sube o baja solo cuando tiene BTC; en efectivo se queda plano.</p>
      </section>
      <DecisionTimeline :rows="decisions" :orders="orders" />
    </div>

    <section class="panel">
      <button class="toggle" @click="showAdvanced = !showAdvanced">{{ showAdvanced ? '▾' : '▸' }} Avanzado: evaluación histórica, límites de riesgo, LLM y bitácora</button>
      <div v-if="showAdvanced" class="adv">
        <div>
          <h2>Evaluación con replay histórico</h2>
          <ReplayPanel :runs="runs" :disabled="agentStatus === 'RUNNING'" @done="refresh(); notify('ok', 'Replay terminado')" @error="(m) => notify('error', m)" />
        </div>
        <div class="two">
          <div>
            <h2>Límites de riesgo</h2>
            <RiskPanel :risk="s.risk" :editable="agentStatus !== 'RUNNING'" @saved="refresh(); notify('ok', 'Límites guardados')" @error="(m) => notify('error', m)" />
          </div>
          <div>
            <h2>LLM local</h2>
            <div v-if="llm" class="small">
              <div>Ollama {{ llm.ollama_version }} · {{ llm.model }} ({{ llm.detalles?.parameter_size }}, {{ llm.detalles?.quantization_level }})</div>
              <div>Hardware: {{ llm.hardware.cpu }} · {{ llm.hardware.ram_gb }} GB · {{ llm.hardware.sistema }}</div>
              <div>Inferencia local: <b :class="llm.local ? 'act-BUY' : 'lvl-error'">{{ llm.local ? 'sí (127.0.0.1)' : 'no' }}</b></div>
            </div>
            <div v-else class="small lvl-error">Ollama no disponible: {{ llmError }}</div>
            <h2 style="margin-top: 16px">Bitácora de eventos</h2>
            <div class="scroll">
              <table>
                <tbody>
                  <tr v-for="e in events" :key="e.id">
                    <td class="small muted nowrap">{{ time(e.ts) }}</td>
                    <td :class="['small', `lvl-${e.level}`]">{{ e.kind }}</td>
                    <td class="small">{{ e.message }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </section>
  </div>
  <div v-else class="page muted">Cargando…</div>
</template>

<style scoped>
.page { max-width: 1240px; margin: 0 auto; padding: 20px 16px 48px; display: grid; gap: 16px; }
header { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }
h1 { font-size: 22px; }
.head-right { display: flex; gap: 8px; align-items: center; }
.paper { background: color-mix(in srgb, var(--warn) 18%, transparent); color: var(--warn); font-weight: 600; }
.banner { margin: 0; padding: 10px 14px; border-radius: 10px; }
.banner.ok { background: color-mix(in srgb, var(--ok) 14%, transparent); }
.banner.error { background: color-mix(in srgb, var(--error) 14%, transparent); }
.controls { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
.two { display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); gap: 16px; align-items: start; }
.toggle { border: 0; background: none; padding: 0; font-weight: 600; color: var(--text); }
.adv { display: grid; gap: 20px; margin-top: 16px; }
.nowrap { white-space: nowrap; }
.fade-enter-active, .fade-leave-active { transition: opacity 0.3s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
section.panel { overflow-x: auto; }
</style>
