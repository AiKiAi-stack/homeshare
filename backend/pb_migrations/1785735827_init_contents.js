/// <reference path="../pb_data/types.d.ts" />
// contents 集合：app#1（视频分享）的唯一数据表
// 规则：读匿名；写需登录；更新/删除 = 仅提交者（superuser 天然绕过）
migrate((app) => {
  const users = app.findCollectionByNameOrId("users")

  const contents = new Collection({
    type: "base",
    name: "contents",
    listRule: "",
    viewRule: "",
    createRule: "@request.auth.id != '' && submitted_by = @request.auth.id",
    updateRule: "@request.auth.id = submitted_by.id",
    deleteRule: "@request.auth.id = submitted_by.id",
    fields: [
      {
        name: "type",
        type: "text",
        required: true,
        max: 50,
      },
      {
        name: "source",
        type: "select",
        required: true,
        values: ["douyin", "xiaohongshu", "other"],
        maxSelect: 1,
      },
      {
        name: "original_url",
        type: "url",
        required: true,
        max: 2000,
      },
      {
        name: "title",
        type: "text",
        required: false,
        max: 500,
      },
      {
        name: "poster",
        type: "file",
        required: false,
        maxSelect: 1,
        maxSize: 10485760,
        mimeTypes: ["image/jpeg", "image/png", "image/webp"],
      },
      {
        name: "video_file",
        type: "file",
        required: false,
        maxSelect: 1,
        maxSize: 524288000,
        mimeTypes: ["video/mp4", "video/webm", "video/quicktime"],
      },
      {
        name: "status",
        type: "select",
        required: true,
        values: ["pending", "downloading", "ready", "failed", "link_only"],
        maxSelect: 1,
      },
      {
        name: "error",
        type: "text",
        required: false,
        max: 500,
      },
      {
        name: "submitted_by",
        type: "relation",
        required: true,
        maxSelect: 1,
        collectionId: users.id,
        cascadeDelete: false,
      },
      // 0.39 起 base 集合不再自动生成 created/updated，需显式声明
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
      "CREATE INDEX idx_contents_status ON contents (status)",
      "CREATE INDEX idx_contents_created ON contents (created)",
    ],
  })

  app.save(contents)
}, (app) => {
  const contents = app.findCollectionByNameOrId("contents")
  app.delete(contents)
})
