<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useProbeStatus } from '../composables/useProbeStatus'
import { latestPerPlatform, PLATFORM_CAPABILITIES } from '../status'
import type { PlatformCapability, ProbeRun } from '../status'

const { probeRuns, load, subscribe } = useProbeStatus()

onMounted(async () => {
  await load()
  await subscribe()
})

const latest = computed(() => latestPerPlatform(probeRuns.value))

function recordOf(cap: PlatformCapability): ProbeRun | undefined {
  return latest.value.find((r) => r.platform === cap.id)
}

type DotState = 'ok' | 'failed' | 'untested'

const STATE: Record<DotState, { cls: string; label: string; classify: string }> = {
  ok: { cls: 'status-ok', label: '正常', classify: '' },
  failed: { cls: 'status-failed', label: '异常', classify: '最近异常：' },
  untested: { cls: 'status-untested', label: '未监测', classify: '' },
}

function stateOf(cap: PlatformCapability): DotState {
  return recordOf(cap)?.status ?? 'untested'
}
</script>

<template>
  <section class="status-page">
    <p class="crumb muted">服务状态</p>
    <h1>已支持平台</h1>
    <p class="muted sub">各平台解析链路健康度，由探针定时复验。未使用的平台不监测，显示为未监测。</p>

    <div class="grid">
      <div v-for="cap in PLATFORM_CAPABILITIES" :key="cap.id" class="pcard card">
        <div class="phead">
          <div class="tile" :style="{ background: cap.brand.bg }">{{ cap.brand.letter }}</div>
          <div class="names">
            <span class="cn">{{ cap.name }}</span>
            <span class="eng muted">{{ cap.eng }}</span>
          </div>
          <span class="dot-wrap" :class="STATE[stateOf(cap)].cls">
            <span class="pulse" aria-hidden="true" />
            {{ STATE[stateOf(cap)].label }}
          </span>
        </div>

        <p class="link muted">{{ cap.linkExample }}</p>

        <div class="features">
          <div class="feat-group">
            <p class="group-label ok">支持</p>
            <p v-for="f in cap.supported" :key="f" class="feat ok">
              <svg class="mark" viewBox="0 0 12 12" aria-hidden="true">
                <path d="M2.5 6.5 5 9l4.5-6" />
              </svg>
              {{ f }}
            </p>
          </div>
          <div class="feat-group">
            <p class="group-label no">暂不支持</p>
            <p v-for="f in cap.unsupported" :key="f" class="feat no">
              <svg class="mark" viewBox="0 0 12 12" aria-hidden="true">
                <path d="M3 3l6 6M9 3l-6 6" />
              </svg>
              {{ f }}
            </p>
          </div>
        </div>

        <p v-if="stateOf(cap) === 'failed'" class="drift">
          {{ STATE.failed.classify }}{{ recordOf(cap)?.classification || '未知' }}
        </p>
      </div>
    </div>
  </section>
</template>

<style scoped>
.status-page {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  padding-top: 0.4rem;
}
.crumb {
  font-size: 0.72rem;
  letter-spacing: 0.06em;
  margin: 0;
  text-transform: uppercase;
}
h1 {
  margin: 0;
  font-size: 1.5rem;
  letter-spacing: -0.02em;
}
.sub {
  margin: 0 0 0.6rem;
  font-size: 0.85rem;
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 0.8rem;
}
.pcard {
  padding: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}
.phead {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}
.tile {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  display: grid;
  place-items: center;
  font-weight: 700;
  font-size: 1.05rem;
  border: 1px solid var(--border-strong);
  flex-shrink: 0;
}
.names {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
  flex: 1;
  min-width: 0;
}
.cn {
  font-weight: 700;
  font-size: 0.95rem;
}
.eng {
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
.dot-wrap {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  font-size: 0.72rem;
  font-weight: 600;
  padding: 0.18rem 0.6rem;
  border-radius: 999px;
  border: 1px solid transparent;
  white-space: nowrap;
}
.pulse {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  display: block;
}
.status-ok {
  color: var(--ok);
  background: rgba(52, 211, 153, 0.14);
  border-color: rgba(52, 211, 153, 0.28);
}
.status-ok .pulse {
  background: var(--ok);
}
.status-failed {
  color: var(--danger);
  background: rgba(255, 92, 122, 0.14);
  border-color: rgba(255, 92, 122, 0.28);
}
.status-failed .pulse {
  background: var(--danger);
}
.status-untested {
  color: var(--text-dim);
  background: rgba(152, 161, 179, 0.1);
  border-color: rgba(152, 161, 179, 0.2);
}
.status-untested .pulse {
  background: var(--text-dim);
}
.link {
  margin: 0;
  font-size: 0.78rem;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
}
.features {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  border-top: 1px solid var(--border);
  padding-top: 0.6rem;
}
.feat-group {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}
.group-label {
  margin: 0;
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.03em;
}
.group-label.ok,
.feat.ok {
  color: var(--ok);
}
.group-label.no,
.feat.no {
  color: var(--text-dim);
  opacity: 0.6;
}
.feat {
  margin: 0;
  font-size: 0.78rem;
  display: flex;
  align-items: center;
  gap: 0.4rem;
}
.mark {
  width: 12px;
  height: 12px;
  flex-shrink: 0;
}
.feat.ok .mark {
  stroke: var(--ok);
  stroke-width: 1.6;
  fill: none;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.feat.no .mark {
  stroke: var(--text-dim);
  stroke-width: 1.6;
  fill: none;
  stroke-linecap: round;
}
.drift {
  margin: 0;
  font-size: 0.75rem;
  color: var(--danger);
}
</style>
