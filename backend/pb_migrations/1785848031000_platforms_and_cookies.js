/// <reference path="../pb_data/types.d.ts" />
// 平台扩展：contents.source 扩为三平台 + 存量回填 + platform_cookies 集合
// （CONTEXT.md「平台」「能力分级」「平台 cookie」）
// 回填规则：source=other 且 URL 命中 bilibili 域名的记录纠正为正确平台
// 注意：快手无 yt-dlp 提取器，实际不支持，故不进入枚举（见 T3 实测）
migrate((app) => {
  // 1. 扩 contents.source 枚举
  const contents = app.findCollectionByNameOrId("contents")
  for (const f of contents.fields) {
    if (f.name === "source" && !f.values.includes("bilibili")) {
      f.values = [...f.values, "bilibili"]
    }
  }
  app.save(contents)

  // 2. 存量回填（一次性）：other -> bilibili
  const toFix = []
  for (const needle of ["bilibili.com", "b23.tv"]) {
    const recs = app.findRecordsByFilter(
      "contents", `source = 'other' && original_url ~ '${needle}'`)
    for (const r of recs) {
      r.set("source", "bilibili")
      toFix.push(r)
    }
  }
  if (toFix.length) {
    app.saveAll(toFix)
  }

  // 3. platform_cookies 集合（每平台一条、全家共用；cookie 敏感，读/写需登录）
  const pc = new Collection({
    type: "base",
    name: "platform_cookies",
    listRule: "@request.auth.id != ''",
    viewRule: "@request.auth.id != ''",
    createRule: "@request.auth.id != ''",
    updateRule: "@request.auth.id != ''",
    deleteRule: "@request.auth.isSuperuser = true",
    fields: [
      {
        name: "platform",
        type: "select",
        required: true,
        values: ["douyin", "xiaohongshu", "bilibili"],
        maxSelect: 1,
      },
      {
        name: "cookie",
        type: "text",
        required: true,
        max: 8000,
      },
      {
        name: "created",
        type: "autodate",
        onCreate: true,
        onUpdate: false,
      },
      {
        name: "updated",
        type: "autodate",
        onCreate: true,
        onUpdate: true,
      },
    ],
    indexes: [
      "CREATE UNIQUE INDEX idx_platform_cookies_platform ON platform_cookies (platform)",
    ],
  })
  app.save(pc)
}, (app) => {
  const pc = app.findCollectionByNameOrId("platform_cookies")
  app.delete(pc)
  const contents = app.findCollectionByNameOrId("contents")
  for (const f of contents.fields) {
    if (f.name === "source") {
      f.values = f.values.filter((v) => v !== "bilibili")
    }
  }
  app.save(contents)
})
