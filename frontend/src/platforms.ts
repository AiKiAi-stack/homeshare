// 平台定义的唯一来源（CONTEXT.md「平台」）：id / 名称 / 域名映射 / 品牌色 / 能力
// 前端 detectSource、SOURCE_LABEL、AddView 下拉、/status 能力矩阵全部由此派生。
// 与 worker probe.py 的 PLATFORM_HOSTS 保持同一域名映射（改这里必须同步改那边，两侧测试有交叉用例）。

import type { ContentSource } from './types'

export interface PlatformDef {
  id: ContentSource
  name: string
  eng: string
  label: string
  hosts: string[]
  linkExample: string
  brand: { bg: string; letter: string }
  supported: string[]
  unsupported: string[]
}

export const PLATFORMS: PlatformDef[] = [
  {
    id: 'douyin',
    name: '抖音',
    eng: 'Douyin',
    label: '抖音',
    hosts: ['douyin', 'iesdouyin'],
    linkExample: 'v.douyin.com',
    brand: { bg: '#0e1420', letter: '抖' },
    supported: ['无水印视频', '标题提取', '封面图', '免 cookie 解析'],
    unsupported: ['图集', '私密/付费内容'],
  },
  {
    id: 'xiaohongshu',
    name: '小红书',
    eng: 'Xiaohongshu',
    label: '小红书',
    hosts: ['xiaohongshu', 'xhslink'],
    linkExample: 'xhslink.cn',
    brand: { bg: '#3a0d1a', letter: '红' },
    supported: ['通用引擎解析（yt-dlp）'],
    unsupported: ['部分内容受 cookie 限制'],
  },
  {
    id: 'bilibili',
    name: '哔哩哔哩',
    eng: 'Bilibili',
    label: 'B 站',
    hosts: ['bilibili', 'b23.tv'],
    linkExample: 'b23.tv',
    brand: { bg: '#12344d', letter: '哔' },
    supported: ['通用引擎解析（yt-dlp）'],
    unsupported: ['部分内容受 cookie 限制'],
  },
]

export const SOURCE_LABEL = Object.fromEntries(
  PLATFORMS.map((p) => [p.id, p.label]),
) as Record<ContentSource, string>
SOURCE_LABEL['other'] = '其他'

/** 从链接域名自动识别来源（与 worker probe.platform_from_url 同一套域名映射） */
export function detectSource(url: string): ContentSource {
  let host = ''
  try {
    host = new URL(url).hostname
  } catch {
    return 'other'
  }
  for (const p of PLATFORMS) {
    if (p.hosts.some((h) => host.includes(h))) return p.id
  }
  return 'other'
}
