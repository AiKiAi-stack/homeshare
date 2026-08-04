import { ref } from 'vue'
import { pb } from '../lib/pb'
import { toast } from '../toast'

interface CookieRecord {
  id: string
  platform: string
  cookie: string
}

/** 各平台 cookie 配置（platform_cookies 集合，每平台一条、全家共用）。读/写需登录。 */
export function usePlatformCookies() {
  const cookies = ref<Record<string, string>>({})

  function hasCookie(platform: string): boolean {
    return !!cookies.value[platform]
  }

  async function load(): Promise<void> {
    try {
      const items = (await pb.collection('platform_cookies').getFullList()) as unknown as CookieRecord[]
      cookies.value = {}
      for (const c of items) cookies.value[c.platform] = c.cookie
    } catch {
      // 集合不可用/未登录时静默
    }
  }

  /** 设置某平台 cookie（有则更新，无则创建） */
  async function setCookie(platform: string, cookie: string): Promise<void> {
    try {
      const items = (await pb.collection('platform_cookies').getFullList({
        filter: `platform = '${platform}'`,
      })) as unknown as CookieRecord[]
      if (items.length) {
        await pb.collection('platform_cookies').update(items[0].id, { cookie })
      } else {
        await pb.collection('platform_cookies').create({ platform, cookie })
      }
      cookies.value[platform] = cookie
    } catch (e) {
      toast(`保存 cookie 失败：${(e as Error).message}`, 'error')
      throw e
    }
  }

  return { cookies, hasCookie, load, setCookie }
}
