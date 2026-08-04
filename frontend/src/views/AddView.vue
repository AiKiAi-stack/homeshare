<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuth } from '../composables/useAuth'
import { useContents } from '../composables/useContents'
import { loginDialogOpen } from '../ui'
import { toast } from '../toast'
import { detectSource, extractUrl } from '../types'
import type { ContentSource } from '../types'
import { PLATFORMS, platformById } from '../platforms'
import type { PlatformDef } from '../platforms'
import PlatformIcon from '../components/PlatformIcon.vue'
import CookieDialog from '../components/CookieDialog.vue'
import { usePlatformCookies } from '../composables/usePlatformCookies'

const route = useRoute()
const router = useRouter()
const { isLoggedIn } = useAuth()
const { addLink } = useContents()

const url = ref((route.query.url as string) ?? '')
const source = ref<ContentSource>('douyin')
const busy = ref(false)
const err = ref('')
const cookies = usePlatformCookies()
const cookieTarget = ref<PlatformDef | null>(null)

onMounted(() => {
  void cookies.load()
})

const selectedPlatform = computed<PlatformDef | undefined>(
  () => platformById(source.value),
)

// 粘贴链接后按域名自动识别来源（抖音/小红书/B站），未识别统一归「其他」
watch(url, (v) => {
  source.value = detectSource(extractUrl(v))
})

async function submit() {
  if (!url.value.trim()) return
  busy.value = true
  err.value = ''
  try {
    await addLink(extractUrl(url.value), source.value)
    toast('已加入下载队列', 'success')
    router.push('/')
  } catch (e) {
    toast((e as Error).message, 'error')
    err.value = (e as Error).message
  } finally {
    busy.value = false
  }
}

async function onCookieSave(cookie: string) {
  const platform = cookieTarget.value
  if (!platform) return
  try {
    await cookies.setCookie(platform.id, cookie)
    toast(`已保存 ${platform.name} cookie`, 'success')
    cookieTarget.value = null
  } catch {
    // setCookie 内部已 toast；保留弹窗便于重填
  }
}
</script>

<template>
  <section class="add">
    <h1>存一条链接</h1>
    <p class="muted">粘贴分享链接，服务器会自动下载视频，全家人立即可看。</p>

    <template v-if="!isLoggedIn">
      <div class="gate card">
        <p class="muted">存内容需要登录（观看不需要）。</p>
        <button class="primary" @click="loginDialogOpen = true">去登录</button>
      </div>
    </template>

    <template v-else>
      <label class="field">
        <span>分享链接</span>
        <textarea
          v-model="url"
          rows="3"
          placeholder="https://v.douyin.com/xxxx/ …"
        ></textarea>
      </label>

      <div class="field">
        <span>来源（粘贴链接自动识别）</span>
        <div class="chips">
          <button
            v-for="p in PLATFORMS"
            :key="p.id"
            type="button"
            class="chip"
            :class="{ active: source === p.id }"
            @click="source = p.id"
          >
            <PlatformIcon :platform="p" :size="22" />
            {{ p.label }}
          </button>
          <button
            type="button"
            class="chip"
            :class="{ active: source === 'other' }"
            @click="source = 'other'"
          >
            <span class="chip-other">其他</span>
          </button>
        </div>
      </div>

      <div v-if="selectedPlatform" class="cookie-row">
        <span class="muted">
          {{ selectedPlatform.name }} cookie：
          <b :class="cookies.hasCookie(selectedPlatform.id) ? 'ok-txt' : ''">
            {{ cookies.hasCookie(selectedPlatform.id) ? '已配置' : '未配置' }}
          </b>
        </span>
        <button class="mini" @click="cookieTarget = selectedPlatform">
          配置
        </button>
      </div>

      <p v-if="err" class="err">{{ err }}</p>

      <button class="primary submit" :disabled="busy || !url.trim()" @click="submit">
        {{ busy ? '提交中…' : '提交' }}
      </button>
    </template>
  </section>

  <CookieDialog :platform="cookieTarget" @close="cookieTarget = null" @save="onCookieSave" />
</template>

<style scoped>
.add {
  display: flex;
  flex-direction: column;
  gap: 0.8rem;
  max-width: 480px;
  margin: 0 auto;
  padding-top: 0.5rem;
}
h1 {
  margin: 0;
  font-size: 1.2rem;
}
.field {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}
.field span {
  font-size: 0.8rem;
  color: var(--text-dim);
}
.gate {
  padding: 1.2rem;
  display: flex;
  flex-direction: column;
  gap: 0.7rem;
  align-items: flex-start;
}
.gate p {
  margin: 0;
  font-size: 0.9rem;
}
.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
.chip {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.35rem 0.75rem 0.35rem 0.4rem;
  border-radius: 12px;
  border: 1px solid var(--border-strong);
  background: var(--panel-2);
  font-size: 0.8rem;
  font-weight: 600;
}
.chip.active {
  border-color: var(--accent-2);
  box-shadow: 0 0 0 2px rgba(79, 157, 255, 0.2);
  color: var(--text);
}
.chip-other {
  padding: 0 0.3rem;
}
.cookie-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  font-size: 0.8rem;
}
.ok-txt {
  color: var(--ok);
}
.mini {
  padding: 0.25rem 0.8rem;
  font-size: 0.75rem;
  border-radius: 8px;
  background: rgba(79, 157, 255, 0.14);
  color: var(--accent-2);
}
.err {
  color: var(--danger);
  font-size: 0.85rem;
  margin: 0;
}
.submit {
  align-self: flex-start;
}
</style>
