// realtime 协议验证：SSE 连接 → 订阅 contents → 断言 create/update/delete 推送
//
// 用法（配合 scripts/e2e_backend.sh 或独立运行，需已起 PocketBase）：
//   PB_BASE_URL=http://127.0.0.1:8090 \
//   PB_ADMIN_EMAIL=admin@test.local PB_ADMIN_PASSWORD=testpass123 \
//   node scripts/realtime_check.mjs
const BASE = process.env.PB_BASE_URL ?? 'http://127.0.0.1:8090'
const ADMIN_EMAIL = process.env.PB_ADMIN_EMAIL ?? 'admin@test.local'
const ADMIN_PASSWORD = process.env.PB_ADMIN_PASSWORD ?? 'testpass123'

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

async function api(method, path, body, token) {
  const res = await fetch(BASE + path, {
    method,
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: token } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  })
  const text = await res.text()
  if (!res.ok) throw new Error(`${method} ${path} -> ${res.status}: ${text.slice(0, 200)}`)
  return text ? JSON.parse(text) : null
}

const adminAuth = await api('POST', '/api/collections/_superusers/auth-with-password',
  { identity: ADMIN_EMAIL, password: ADMIN_PASSWORD })

const RT_EMAIL = `rt${Date.now()}@test.local`
let user
let uAuth
let ctrl
let recId = null
let passed = false

try {
  user = await api('POST', '/api/collections/users/records',
    { email: RT_EMAIL, password: 'rtpass123', passwordConfirm: 'rtpass123' }, adminAuth.token)
  uAuth = await api('POST', '/api/collections/users/auth-with-password',
    { identity: RT_EMAIL, password: 'rtpass123' })

  ctrl = new AbortController()
  const res = await fetch(`${BASE}/api/realtime`, {
    headers: { Authorization: uAuth.token },
    signal: ctrl.signal,
  })
  if (!res.ok || !res.body) throw new Error(`SSE 连接失败: ${res.status}`)
  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buf = ''
  let clientId = null
  const received = []

  function parseBuffer() {
    const lines = buf.split('\n')
    buf = lines.pop()
    let currentEvent = null
    for (const line of lines) {
      const ev = line.match(/^event:(\S+)/)
      // 注意：PocketBase WriteSSE 的 "event:" 与 "data:" 冒号后均无空格
      // （Go 源码 []byte("event:"+name) / []byte("data:") 直接拼 payload）
      const d = line.match(/^data:(.+)$/)
      if (ev) currentEvent = ev[1]
      if (d && d[1]) {
        const data = JSON.parse(d[1])
        if (currentEvent === 'PB_CONNECT') {
          clientId = data.clientId
        } else if (data && data.action) {
          received.push({ action: data.action, id: data.record?.id })
        }
        currentEvent = null
      }
    }
  }

  // 顺序阻塞读（undici reader 不支持并发 read，不能与定时器 race）
  async function readUntil(predicate) {
    while (!predicate()) {
      const { value, done } = await reader.read()
      if (done) return false
      buf += decoder.decode(value, { stream: true })
      parseBuffer()
    }
    return true
  }

  // 1. 建立 SSE 连接并拿到 clientId
  if (!(await readUntil(() => clientId !== null))) throw new Error('SSE 连接/PB_CONNECT 失败')

  // 2. 订阅 contents（0.39 协议：subscriptions 为主题字符串数组）
  await api('POST', '/api/realtime', { clientId, subscriptions: ['contents/*'] }, uAuth.token)

  // 3. create / update / delete 并等待对应推送
  const created = await api('POST', '/api/collections/contents/records',
    { type: 'video', source: 'other', original_url: 'https://v.douyin.com/rt/', status: 'pending', submitted_by: user.id },
    uAuth.token)
  recId = created.id
  await readUntil(() => received.some((e) => e.action === 'create' && e.id === recId))

  await api('PATCH', `/api/collections/contents/records/${recId}`, { status: 'ready' }, adminAuth.token)
  await readUntil(() => received.some((e) => e.action === 'update' && e.id === recId))

  await api('DELETE', `/api/collections/contents/records/${recId}`, null, uAuth.token)
  await readUntil(() => received.some((e) => e.action === 'delete' && e.id === recId))

  const got = received.map((e) => `${e.action}:${e.id}`)
  console.log('收到推送:', got)
  passed = ['create', 'update', 'delete'].every((a) =>
    received.some((e) => e.action === a && e.id === recId))
  console.log(passed ? 'REALTIME OK ✅' : 'REALTIME FAIL ❌')
} finally {
  // 清理（先删记录再删用户，避免 required relation 冲突）
  if (recId && uAuth) {
    try { await api('DELETE', `/api/collections/contents/records/${recId}`, null, uAuth.token) } catch { /* ignore */ }
  }
  if (user) {
    try { await api('DELETE', `/api/collections/users/records/${user.id}`, null, adminAuth.token) } catch { /* ignore */ }
  }
  try { ctrl?.abort() } catch { /* ignore */ }
}

process.exit(passed ? 0 : 1)
