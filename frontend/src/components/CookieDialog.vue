<script setup lang="ts">
import { ref } from 'vue'
import type { PlatformDef } from '../platforms'

defineProps<{
  platform: PlatformDef | null
}>()

const emit = defineEmits<{
  close: []
  save: [cookie: string]
}>()

const cookie = ref('')

function save() {
  if (!cookie.value.trim()) return
  emit('save', cookie.value.trim())
}
</script>

<template>
  <div v-if="platform" class="overlay" @click.self="emit('close')">
    <div class="dialog card">
      <h2>配置{{ platform.name }} cookie</h2>
      <p class="muted guide">
        部分内容需要登录 cookie 才能解析。获取方法：电脑浏览器登录{{
          platform.name
        }} → 按 F12 打开开发者工具 → Network（网络）标签 → 刷新页面 → 点任意请求 →
        复制请求头里的 <code>Cookie</code> 值，粘贴到下方。
      </p>
      <textarea
        v-model="cookie"
        rows="4"
        placeholder="Cookie: …"
        spellcheck="false"
      ></textarea>
      <div class="actions">
        <button @click="emit('close')">取消</button>
        <button class="primary" :disabled="!cookie.trim()" @click="save">保存</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  z-index: 100;
  background: rgba(5, 7, 11, 0.72);
  backdrop-filter: blur(6px);
  -webkit-backdrop-filter: blur(6px);
  display: grid;
  place-items: center;
  padding: 1rem;
}
.dialog {
  width: 100%;
  max-width: 440px;
  padding: 1.1rem;
  display: flex;
  flex-direction: column;
  gap: 0.8rem;
}
h2 {
  margin: 0;
  font-size: 1.05rem;
}
.guide {
  margin: 0;
  font-size: 0.8rem;
  line-height: 1.6;
}
.guide code {
  background: var(--panel-3);
  padding: 0.1rem 0.35rem;
  border-radius: 6px;
  font-size: 0.75rem;
}
.actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.5rem;
}
</style>
