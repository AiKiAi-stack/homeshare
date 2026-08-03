/// <reference path="../pb_data/types.d.ts" />
// 安全：contents.error 字段仅「提交者本人 / superuser」可见
// 读是匿名的（listRule/viewRule 为空），原始错误信息（路径、内部细节）不能暴露给
// 非提交者；前端失败卡片的错误详情仅提交者可见，其他人只见「下载失败」状态。
//
// 实现注意（0.39 JSVM）：
//  - API 全小写：e.auth / e.hasSuperuserAuth() / e.records / rec.hide()
//  - 事件对所有集合触发，必须按集合名守卫（否则 users 等集合报错）
//  - view/list 事件的默认响应写入都在同一条 handler 链上：
//    不调 e.next() 会中断链导致响应为空（两个事件都要）
onRecordViewRequest((e) => {
  if (e.collection && e.collection.name === "contents" && !e.hasSuperuserAuth()) {
    const rec = e.record
    if (rec && rec.get("submitted_by") !== (e.auth ? e.auth.id : "")) {
      rec.hide("error")
    }
  }
  return e.next()
})

onRecordsListRequest((e) => {
  if (e.collection && e.collection.name === "contents" && !e.hasSuperuserAuth()) {
    const authId = e.auth ? e.auth.id : ""
    for (const rec of e.records || []) {
      if (rec && rec.get("submitted_by") !== authId) {
        rec.hide("error")
      }
    }
  }
  return e.next()
})
