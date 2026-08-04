/// <reference path="../pb_data/types.d.ts" />
// probe_runs 集合：探针旁路健康检查结果（见 CONTEXT.md「探针」「服务状态」、ADR-0001）
// 规则：读匿名（家人看服务状态）；写仅 superuser（worker 探针使用；superuser 天然绕过规则）
migrate((app) => {
  const probe_runs = new Collection({
    type: "base",
    name: "probe_runs",
    listRule: "",
    viewRule: "",
    createRule: "@request.auth.isSuperuser = true",
    updateRule: "@request.auth.isSuperuser = true",
    deleteRule: "@request.auth.isSuperuser = true",
    fields: [
      {
        name: "platform",
        type: "text",
        required: true,
        max: 50,
      },
      {
        name: "status",
        type: "select",
        required: true,
        values: ["ok", "failed", "untested"],
        maxSelect: 1,
      },
      {
        name: "classification",
        type: "select",
        required: false,
        values: ["link_expired", "parser_drift", "anti_crawl", "watermark_source_down", "env", "unknown"],
        maxSelect: 1,
      },
      {
        name: "error",
        type: "text",
        required: false,
        max: 500,
      },
      {
        name: "golden_link",
        type: "url",
        required: false,
        max: 2000,
      },
      {
        name: "evidence",
        type: "text",
        required: false,
        max: 20000,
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
      "CREATE INDEX idx_probe_runs_platform_created ON probe_runs (platform, created)",
    ],
  })

  app.save(probe_runs)
}, (app) => {
  const probe_runs = app.findCollectionByNameOrId("probe_runs")
  app.delete(probe_runs)
})
