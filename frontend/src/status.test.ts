import { describe, expect, it } from 'vitest'
import type { ProbeRun, ServiceLevel } from './status'
import { aggregateStatus, latestPerPlatform } from './status'

function run(platform: string, status: ProbeRun['status'], created: string): ProbeRun {
  return {
    id: `${platform}-${created}`,
    platform,
    status,
    classification: '',
    error: '',
    golden_link: '',
    evidence: '',
    created,
  }
}

describe('latestPerPlatform', () => {
  it('每平台只留最新一条', () => {
    const runs = [
      run('douyin', 'ok', '2026-08-01T00:00:00Z'),
      run('douyin', 'failed', '2026-08-02T00:00:00Z'),
      run('bilibili', 'ok', '2026-08-01T00:00:00Z'),
    ]
    const latest = latestPerPlatform(runs)
    expect(latest).toHaveLength(2)
    expect(latest.find((r) => r.platform === 'douyin')?.status).toBe('failed')
  })
})

describe('aggregateStatus', () => {
  it('无监测结果 → null（角标隐藏）', () => {
    expect(aggregateStatus([])).toBeNull()
  })

  it('只有 untested → null', () => {
    expect(aggregateStatus([run('douyin', 'untested', '2026-08-01T00:00:00Z')])).toBeNull()
  })

  it('全绿 → ok', () => {
    const runs = [
      run('douyin', 'ok', '2026-08-01T00:00:00Z'),
      run('bilibili', 'ok', '2026-08-01T00:00:00Z'),
      run('bilibili', 'untested', '2026-08-01T00:00:00Z'),
    ]
    expect(aggregateStatus(runs)).toBe('ok')
  })

  it('全红 → danger', () => {
    const runs = [
      run('douyin', 'failed', '2026-08-01T00:00:00Z'),
      run('bilibili', 'failed', '2026-08-01T00:00:00Z'),
    ]
    expect(aggregateStatus(runs)).toBe('danger')
  })

  it('至少一红非全红 → warn', () => {
    const runs = [
      run('douyin', 'ok', '2026-08-01T00:00:00Z'),
      run('bilibili', 'failed', '2026-08-01T00:00:00Z'),
    ]
    expect(aggregateStatus(runs)).toBe('warn')
  })

  it('untested 不计入聚合', () => {
    const runs = [run('douyin', 'ok', '2026-08-01T00:00:00Z'), run('bilibili', 'untested', '2026-08-01T00:00:00Z')]
    expect(aggregateStatus(runs)).toBe('ok')
  })
})
