// 服务状态（CONTEXT.md「服务状态」、ADR-0001）：probe_runs 数据 → 聚合健康度

export type ProbeRunStatus = 'ok' | 'failed' | 'untested'
export type ServiceLevel = 'ok' | 'warn' | 'danger'

export interface ProbeRun {
  id: string
  platform: string
  status: ProbeRunStatus
  classification: string
  error: string
  golden_link: string
  evidence: string
  created: string
}

// 能力矩阵：来自 platforms.ts 平台定义（worker 路由 + 解析能力），不是愿望清单
export { PLATFORMS as PLATFORM_CAPABILITIES } from './platforms'
export type { PlatformDef as PlatformCapability } from './platforms'

/** 每平台只保留最新一条探针结果（按 created 取最大者，与输入顺序无关） */
export function latestPerPlatform(runs: ProbeRun[]): ProbeRun[] {
  const latest = new Map<string, ProbeRun>()
  for (const r of runs) {
    const cur = latest.get(r.platform)
    if (!cur || r.created > cur.created) latest.set(r.platform, r)
  }
  return [...latest.values()]
}

/**
 * 聚合健康度：全绿→ok；至少一红非全红→warn；全红→danger；未监测(untested)不计入；
 * 无任何监测结果→null（角标隐藏）
 */
export function aggregateStatus(runs: ProbeRun[]): ServiceLevel | null {
  const latest = latestPerPlatform(runs).filter((r) => r.status !== 'untested')
  if (latest.length === 0) return null
  const failed = latest.filter((r) => r.status === 'failed').length
  if (failed === 0) return 'ok'
  if (failed === latest.length) return 'danger'
  return 'warn'
}
