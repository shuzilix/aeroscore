import { useParams, Link } from 'react-router-dom'
import { sites } from '../data'
import ScoreBadge from './ScoreBadge'
import CheckRow from './CheckRow'

const GRADE_HEX: Record<string, string> = {
  A: '#22C55E',
  B: '#84CC16',
  C: '#EAB308',
  D: '#F97316',
  F: '#EF4444',
}

export default function SiteDetail() {
  const { siteName } = useParams<{ siteName: string }>()
  const site = sites.find(s => s.site === decodeURIComponent(siteName ?? ''))

  if (!site) {
    return (
      <div className="min-h-screen bg-[#0A0A0F] flex items-center justify-center">
        <div className="text-center">
          <p className="font-mono text-[#6B6B80]">site not found</p>
          <Link to="/" className="mt-4 inline-block font-mono text-sm text-[#4A7FA5] hover:underline">
            ← back
          </Link>
        </div>
      </div>
    )
  }

  const passes = site.checks.filter(c => c.status === 'pass').length
  const warns  = site.checks.filter(c => c.status === 'warn').length
  const fails  = site.checks.filter(c => c.status === 'fail').length
  const nas    = site.checks.filter(c => c.status === 'na').length
  const gradeHex = GRADE_HEX[site.grade] ?? '#6B6B80'

  const statItems = [
    { count: passes, label: 'pass',  color: '#22C55E' },
    { count: warns,  label: 'warn',  color: '#EAB308' },
    { count: fails,  label: 'fail',  color: '#EF4444' },
    ...(nas > 0 ? [{ count: nas, label: 'n/a', color: '#6B6B80' }] : []),
  ]

  return (
    <div className="min-h-screen bg-[#0A0A0F]">
      <header className="border-b border-[#1E1E2E] px-8 pt-6 pb-8 max-w-5xl mx-auto">
        <Link
          to="/"
          className="font-mono text-[10px] text-[#6B6B80] hover:text-[#E8E8EC] uppercase tracking-widest mb-6 inline-block transition-colors"
        >
          ← AEROSCORE
        </Link>
        <div className="flex items-end justify-between gap-6 flex-wrap">
          <div>
            <h1 className="font-mono text-2xl text-[#E8E8EC] tracking-tight">{site.site}</h1>
            <a
              href={`https://${site.site}`}
              target="_blank"
              rel="noreferrer"
              className="font-mono text-xs text-[#4A7FA5] hover:underline mt-1 inline-block"
            >
              https://{site.site} ↗
            </a>
          </div>
          <div className="flex items-center gap-5">
            <ScoreBadge grade={site.grade} size="lg" />
            <div>
              <div className="font-mono text-3xl leading-none" style={{ color: gradeHex }}>
                {site.total_score}
              </div>
              <div className="font-mono text-xs text-[#6B6B80] mt-1">/ {site.max_score} pts</div>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-8 py-8">
        {/* Stats row */}
        <div className="flex w-fit border border-[#1E1E2E] mb-8">
          {statItems.map((s, i) => (
            <div
              key={s.label}
              className={`px-6 py-3 bg-[#13131A] ${i > 0 ? 'border-l border-[#1E1E2E]' : ''}`}
            >
              <div className="font-mono text-xl leading-none" style={{ color: s.color }}>
                {s.count}
              </div>
              <div className="font-mono text-[10px] text-[#6B6B80] uppercase tracking-widest mt-1">
                {s.label}
              </div>
            </div>
          ))}
        </div>

        {/* Checks table */}
        <table className="w-full text-sm border-collapse border border-[#1E1E2E]">
          <thead>
            <tr className="border-b border-[#1E1E2E] bg-[#13131A]">
              <th className="py-2 pl-4 pr-3 w-6 font-mono text-[10px] text-[#6B6B80] uppercase tracking-widest" />
              <th className="text-left py-2 pr-6 font-mono text-[10px] text-[#6B6B80] uppercase tracking-widest">
                Check
              </th>
              <th className="text-right py-2 pr-6 w-24 font-mono text-[10px] text-[#6B6B80] uppercase tracking-widest">
                Score
              </th>
              <th className="text-left py-2 pr-4 font-mono text-[10px] text-[#6B6B80] uppercase tracking-widest">
                Detail
              </th>
            </tr>
          </thead>
          <tbody>
            {site.checks.map(check => (
              <CheckRow key={check.check_id} check={check} />
            ))}
          </tbody>
        </table>
      </main>
    </div>
  )
}
