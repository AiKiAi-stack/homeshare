import PocketBase from 'pocketbase'
import type { ContentRecord } from '../types'

export const pb = new PocketBase(import.meta.env.VITE_PB_URL ?? window.location.origin)

export function fileUrl(rec: ContentRecord, field: 'poster' | 'video_file'): string {
  const name = rec[field]
  if (!name) return ''
  return pb.files.getUrl(rec, name)
}

export function extractUrl(text: string): string {
  const m = text.match(/https?:\/\/[^\s，。、"'<>]+/i)
  return m ? m[0] : text.trim()
}
