import type { CheckResult } from '../types'

interface Props {
  check: CheckResult;
}

const STATUS_COLOR: Record<string, string> = {
  pass: '#22C55E',
  warn: '#EAB308',
  fail: '#EF4444',
  na:   '#6B6B80',
}

export default function CheckRow({ check }: Props) {
  const dotColor = STATUS_COLOR[check.status] ?? '#6B6B80'
  const scoreColor = check.status === 'na' ? '#6B6B80' : dotColor

  return (
    <tr className="border-b border-[#1E1E2E] hover:bg-[#13131A] transition-colors">
      <td className="py-3 pl-4 pr-3 w-6 align-top">
        <span style={{ color: dotColor, fontSize: 9, lineHeight: '20px' }}>●</span>
      </td>
      <td className="py-3 pr-6 align-top whitespace-nowrap">
        <span className="font-mono text-xs text-[#6B6B80] tracking-tight">
          {check.check_id}
        </span>
      </td>
      <td className="py-3 pr-6 text-right align-top whitespace-nowrap">
        <span className="font-mono text-xs" style={{ color: scoreColor }}>
          {check.score}
        </span>
        <span className="font-mono text-xs text-[#6B6B80]">/{check.max_score}</span>
      </td>
      <td className="py-3 pr-4 text-sm text-[#6B6B80] leading-relaxed align-top">
        {check.detail}
      </td>
    </tr>
  )
}
