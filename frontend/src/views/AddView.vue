<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuth } from '../composables/useAuth'
import { useContents } from '../composables/useContents'
import { loginDialogOpen } from '../ui'
import { extractUrl } from '../lib/pb'
import type { ContentSource } from '../types'

const route = useRoute()
const router = useRouter()
const { isLoggedIn } = useAuth()
const { addLink } = useContents()

const url = ref((route.query.url as string) ?? '')
const source = ref<ContentSource>('douyin')
const busy = ref(false)
const err = ref('')

async function submit() {
  if (!url.value.trim()) return
  busy.value = true
  err.value = ''
  try {
    await addLink(extractUrl(url.value), source.value)
    router.push('/')
  } catch (e) {
    err.value = (e as Error).message
  } finally {
    busy.value = false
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

      <label class="field">
        <span>来源</span>
        <select v-model="source">
          <option value="douyin">抖音</option>
          <option value="xiaohongshu">小红书</option>
          <option value="other">其他</option>
        </select>
      </label>

      <p v-if="err" class="err">{{ err }}</p>

      <button class="primary submit" :disabled="busy || !url.trim()" @click="submit">
        {{ busy ? '提交中…' : '提交' }}
      </button>
    </template>
  </section>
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
.err {
  color: var(--danger);
  font-size: 0.85rem;
  margin: 0;
}
.submit {
  align-self: flex-start;
}
</style>
