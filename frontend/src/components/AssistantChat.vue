<script setup lang="ts">
import { nextTick, ref } from 'vue'
import { api } from '../api'
import type { ChatMsg } from '../types'

const msgs = ref<ChatMsg[]>([
  { role: 'assistant', content: 'Hola, soy el asistente del agente. Pregúntame qué está haciendo, por qué compró o vendió, o cómo vamos. Solo explico: no puedo operar ni cambiar nada.' },
])
const input = ref('')
const loading = ref(false)
const box = ref<HTMLElement | null>(null)
const sugerencias = ['¿Cómo vamos?', '¿Por qué vendiste el 30 de noviembre?', '¿Qué harías con los datos de hoy?', '¿Qué significa el filtro de tendencia?']

async function enviar(texto?: string) {
  const q = (texto ?? input.value).trim()
  if (!q || loading.value) return
  const historial = msgs.value.slice(1).slice(-6)
  msgs.value.push({ role: 'user', content: q })
  input.value = ''
  loading.value = true
  await scroll()
  try {
    const r = await api.assistant(q, historial)
    msgs.value.push({ role: 'assistant', content: `${r.answer}` })
  } catch (e) {
    msgs.value.push({ role: 'assistant', content: `No pude responder: ${(e as Error).message}` })
  } finally {
    loading.value = false
    await scroll()
  }
}

async function scroll() {
  await nextTick()
  box.value?.scrollTo({ top: box.value.scrollHeight, behavior: 'smooth' })
}
</script>

<template>
  <section class="panel chat">
    <h2>Pregúntale al agente <span class="small muted">· LLM local, solo explica</span></h2>
    <div ref="box" class="msgs">
      <div v-for="(m, i) in msgs" :key="i" :class="['msg', m.role]">{{ m.content }}</div>
      <div v-if="loading" class="msg assistant typing"><span /><span /><span /></div>
    </div>
    <div class="chips">
      <button v-for="sg in sugerencias" :key="sg" class="chip-btn small" :disabled="loading" @click="enviar(sg)">{{ sg }}</button>
    </div>
    <form class="row" @submit.prevent="enviar()">
      <input v-model="input" placeholder="Escribe tu pregunta…" maxlength="500" :disabled="loading" />
      <button class="primary" :disabled="loading || !input.trim()">Enviar</button>
    </form>
  </section>
</template>

<style scoped>
.chat { display: flex; flex-direction: column; min-height: 420px; }
.msgs { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; max-height: 360px; padding: 4px; }
.msg { max-width: 88%; padding: 9px 12px; border-radius: 12px; white-space: pre-wrap; line-height: 1.45; }
.msg.assistant { background: var(--bg); align-self: flex-start; border-bottom-left-radius: 4px; }
.msg.user { background: var(--accent); color: #fff; align-self: flex-end; border-bottom-right-radius: 4px; }
.typing { display: flex; gap: 4px; }
.typing span { width: 7px; height: 7px; border-radius: 50%; background: var(--muted); animation: blink 1.2s infinite; }
.typing span:nth-child(2) { animation-delay: 0.2s; }
.typing span:nth-child(3) { animation-delay: 0.4s; }
@keyframes blink { 0%, 80%, 100% { opacity: 0.25; } 40% { opacity: 1; } }
.chips { display: flex; gap: 6px; flex-wrap: wrap; margin: 10px 0; }
.chip-btn { border-radius: 999px; padding: 4px 10px; background: var(--chip); border-color: transparent; }
.row { display: flex; gap: 8px; }
.row input { flex: 1; min-width: 0; }
</style>
