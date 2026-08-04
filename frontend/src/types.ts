export type ContentStatus = 'pending' | 'downloading' | 'ready' | 'failed' | 'link_only'
export type ContentSource = 'douyin' | 'xiaohongshu' | 'bilibili' | 'kuaishou' | 'other'

export interface UserRef {
  id: string
  email: string
}

export interface ContentRecord {
  id: string
  collectionId: string
  collectionName: string
  type: string
  source: ContentSource
  original_url: string
  title: string
  poster: string
  video_file: string
  status: ContentStatus
  error: string
  submitted_by: string
  created: string
  updated: string
  expand?: {
    submitted_by?: UserRef
  }
}

export const STATUS_LABEL: Record<ContentStatus, string> = {
  pending: '等待下载',
  downloading: '下载中',
  ready: '可播放',
  failed: '失败',
  link_only: '原始链接',
}

export const SOURCE_LABEL: Record<ContentSource, string> = {
  douyin: '抖音',
  xiaohongshu: '小红书',
  bilibili: 'B 站',
  kuaishou: '快手',
  other: '其他',
}

export function formatTime(iso: string): string {
  const d = new Date(iso)
  const diff = Date.now() - d.getTime()
  const min = Math.floor(diff / 60000)
  if (min < 1) return '刚刚'
  if (min < 60) return `${min} 分钟前`
  const hr = Math.floor(min / 60)
  if (hr < 24) return `${hr} 小时前`
  const day = Math.floor(hr / 24)
  if (day < 7) return `${day} 天前`
  return d.toLocaleDateString('zh-CN')
}

/** 从分享文本中提取第一个 URL（抖音/小红书分享文案常带前后缀） */
export function extractUrl(text: string): string {
  const m = text.match(/https?:\/\/[^\s，。、"'<>]+/i)
  return m ? m[0] : text.trim()
}

/** 从链接域名自动识别来源（与 worker probe.platform_from_url 同一套规则） */
export function detectSource(url: string): ContentSource {
  let host = ''
  try {
    host = new URL(url).hostname
  } catch {
    return 'other'
  }
  if (host.includes('douyin') || host.includes('iesdouyin')) return 'douyin'
  if (host.includes('xiaohongshu') || host.includes('xhslink')) return 'xiaohongshu'
  if (host.includes('bilibili') || host.includes('b23.tv')) return 'bilibili'
  if (host.includes('kuaishou')) return 'kuaishou'
  return 'other'
}
