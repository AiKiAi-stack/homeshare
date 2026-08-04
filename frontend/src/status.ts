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

export interface PlatformCapability {
  id: string
  name: string
  eng: string
  linkExample: string
  brand: { bg: string; letter: string }
  supported: string[]
  unsupported: string[]
}

// 能力矩阵：来自代码事实（worker 路由 + 解析能力），不是愿望清单
export const PLATFORM_CAPABILITIES: PlatformCapability[] = [
  {
    id: 'douyin',
    name: '抖音',
    eng: 'Douyin',
    linkExample: 'v.douyin.com',
    brand: { bg: '#0e1420', letter: '抖' },
    supported: ['无水印视频', '标题提取', '封面图', '免 cookie 解析'],
    unsupported: ['图集', '私密/付费内容'],
  },
  {
    id: 'xiaohongshu',
    name: '小红书',
    eng: 'Xiaohongshu',
    linkExample: 'xhslink.com',
    brand: { bg: '#3a0d1a', letter: '红' },
    supported: ['通用引擎解析（yt-dlp）'],
    unsupported: ['部分内容受 cookie 限制'],
  },
  {
    id: 'bilibili',
    name: '哔哩哔哩',
    eng: 'Bilibili',
    linkExample: 'b23.tv',
    brand: { bg: '#12344d', letter: '哔' },
    supported: ['通用引擎解析（yt-dlp）'],
    unsupported: ['部分内容受 cookie 限制'],
  },
  {
    id: 'kuaishou',
    name: '快手',
    eng: 'Kuaishou',
    linkExample: 'v.kuaishou.com',
    brand: { bg: '#3a2a0d', letter: '快' },
    supported: ['通用引擎解析（yt-dlp）'],
    unsupported: ['部分内容受 cookie 限制'],
  },
]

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
