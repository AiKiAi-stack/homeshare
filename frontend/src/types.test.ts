import { describe, expect, it } from 'vitest'
import { detectSource, extractUrl, formatTime, isNeedsCookieError, SOURCE_LABEL, STATUS_LABEL } from './types'

describe('extractUrl', () => {
  it('从分享文案中提取 URL', () => {
    expect(extractUrl('【抖音】好可爱！https://v.douyin.com/abc123/ 复制此链接')).toBe(
      'https://v.douyin.com/abc123/',
    )
  })

  it('处理纯链接', () => {
    expect(extractUrl('https://v.douyin.com/xyz/')).toBe('https://v.douyin.com/xyz/')
  })

  it('无 URL 时返回原文本', () => {
    expect(extractUrl('  没有链接的内容  ')).toBe('没有链接的内容')
  })
})

describe('formatTime', () => {
  it('刚刚（1 分钟内）', () => {
    expect(formatTime(new Date(Date.now() - 30000).toISOString())).toBe('刚刚')
  })

  it('分钟/小时/天', () => {
    expect(formatTime(new Date(Date.now() - 5 * 60000).toISOString())).toBe('5 分钟前')
    expect(formatTime(new Date(Date.now() - 3 * 3600000).toISOString())).toBe('3 小时前')
    expect(formatTime(new Date(Date.now() - 2 * 86400000).toISOString())).toBe('2 天前')
  })
})

describe('detectSource', () => {
  it('按域名识别来源', () => {
    expect(detectSource('https://v.douyin.com/abc/')).toBe('douyin')
    expect(detectSource('https://www.douyin.com/video/123')).toBe('douyin')
    expect(detectSource('https://www.iesdouyin.com/share/video/1/')).toBe('douyin')
    expect(detectSource('https://www.xiaohongshu.com/explore/abc')).toBe('xiaohongshu')
    expect(detectSource('https://xhslink.com/a/b')).toBe('xiaohongshu')
    expect(detectSource('https://xhslink.cn/o/abc')).toBe('xiaohongshu')
    expect(detectSource('https://www.bilibili.com/video/BV1xx')).toBe('bilibili')
    expect(detectSource('https://b23.tv/abc')).toBe('bilibili')
  })

  it('未知/无效链接归为 other', () => {
    expect(detectSource('https://weibo.com/x')).toBe('other')
    expect(detectSource('https://v.kuaishou.com/abc')).toBe('other')
    expect(detectSource('不是链接')).toBe('other')
  })
})

describe('isNeedsCookieError', () => {
  it('识别 worker 的需-cookie 提示', () => {
    expect(isNeedsCookieError('需配置平台 cookie：请在内容处配置后重试')).toBe(true)
    expect(isNeedsCookieError('Unsupported URL')).toBe(false)
    expect(isNeedsCookieError(undefined)).toBe(false)
  })
})

describe('labels', () => {
  it('状态标签覆盖全部状态', () => {
    for (const s of ['pending', 'downloading', 'ready', 'failed', 'link_only']) {
      expect(STATUS_LABEL[s as keyof typeof STATUS_LABEL]).toBeTruthy()
    }
  })

  it('来源标签覆盖全部来源', () => {
    for (const s of ['douyin', 'xiaohongshu', 'bilibili', 'other']) {
      expect(SOURCE_LABEL[s as keyof typeof SOURCE_LABEL]).toBeTruthy()
    }
  })
})
