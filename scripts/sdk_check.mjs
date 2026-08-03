// SDK 运行时兼容性检查：用部署前端实际使用的官方 SDK（frontend/node_modules）
// 对 PocketBase 实例走全部 REST 路径，验证 SDK 与服务器版本兼容
//
// 前置：frontend 已 npm install；实例已启动
// 用法：PB_BASE_URL=http://127.0.0.1:8090 \
//   PB_ADMIN_EMAIL=admin@test.local PB_ADMIN_PASSWORD=testpass123 \
//   node scripts/sdk_check.mjs
import PocketBase from '../frontend/node_modules/pocketbase/dist/pocketbase.es.mjs'

const BASE = process.env.PB_BASE_URL ?? 'http://127.0.0.1:8090'
const ADMIN_EMAIL = process.env.PB_ADMIN_EMAIL ?? 'admin@test.local'
const ADMIN_PASSWORD = process.env.PB_ADMIN_PASSWORD ?? 'testpass123'
const EMAIL = `sdk${Date.now()}@test.local`
const results = []

function check(name, cond) {
  results.push(cond)
  console.log(`${cond ? 'PASS' : 'FAIL'}  ${name}`)
}

// superuser（worker 路径）
const admin = new PocketBase(BASE)
await admin.collection('_superusers').authWithPassword(ADMIN_EMAIL, ADMIN_PASSWORD)
check('superuser authWithPassword', !!admin.authStore.token)

// 用户（前端路径）
const userPb = new PocketBase(BASE)
const user = await userPb.collection('users').create({
  email: EMAIL, password: 'sdkpass123', passwordConfirm: 'sdkpass123',
})
await userPb.collection('users').authWithPassword(EMAIL, 'sdkpass123')
check('user create + authWithPassword', !!userPb.authStore.model?.id)

// 匿名读（接收方路径）
const anon = new PocketBase(BASE)
const list0 = await anon.collection('contents').getList(1, 100, { sort: '-created' })
check('anonymous getList', Array.isArray(list0.items))

// 创建记录（含 submitted_by，模拟前端 addLink）
const created = await userPb.collection('contents').create({
  type: 'video', source: 'douyin',
  original_url: 'https://v.douyin.com/sdk/',
  status: 'pending', submitted_by: userPb.authStore.model.id,
})
check('create record with submitted_by', !!created.id)

// getOne + expand（播放页路径）
const one = await userPb.collection('contents').getOne(created.id, { expand: 'submitted_by' })
check('getOne with expand', one.expand?.submitted_by?.email === EMAIL)

// 文件 URL（播放器路径，无文件时应返回空串）
const noFile = userPb.files.getURL(one, one.video_file)
check('files.getURL empty file', noFile === '')

// 更新（worker 的 superuser 路径）
await admin.collection('contents').update(created.id, { status: 'ready' })
const updated = await anon.collection('contents').getOne(created.id)
check('superuser update + anonymous view', updated.status === 'ready')

// 删除（前端路径）
await userPb.collection('contents').delete(created.id)
const after = await anon.collection('contents').getList(1, 100)
check('delete', !after.items.some((r) => r.id === created.id))

// 清理用户
await admin.collection('users').delete(user.id)

const ok = results.every(Boolean)
console.log(`\n${results.filter(Boolean).length}/${results.length} passed`)
console.log(ok ? 'SDK RUNTIME OK ✅' : 'SDK RUNTIME FAIL ❌')
process.exit(ok ? 0 : 1)
