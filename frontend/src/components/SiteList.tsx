import { Link } from 'react-router-dom'
import type { SiteScore } from '../types'
import ScoreBadge from './ScoreBadge'
import { sites } from '../data'

const GRADE_HEX: Record<string, string> = {
  A: '#22C55E',
  B: '#84CC16',
  C: '#EAB308',
  D: '#F97316',
  F: '#EF4444',
}

const GRADE_ORDER = ['A', 'B', 'C', 'D', 'F'] as const

function ScoreBar({ pct, grade }: { pct: number; grade: string }) {
  const color = GRADE_HEX[grade] ?? '#6B6B80'
  return (
    <div className="h-px w-full bg-[#1E1E2E] overflow-hidden">
      <div style={{ width: `${pct}%`, backgroundColor: color, height: '100%' }} />
    </div>
  )
}

function StatPanel({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex-1 bg-[#13131A] p-5">
      <div className="font-mono text-[10px] text-[#6B6B80] uppercase tracking-widest mb-3">
        {label}
      </div>
      {children}
    </div>
  )
}

export default function SiteList() {
  const llmsCount = sites.filter(s =>
    s.checks.find(c => c.check_id === 'llms-txt-exists')?.status === 'pass'
  ).length

  const bestSite = sites[0]

  const bestGradeIdx = GRADE_ORDER.findIndex(g => sites.some(s => s.grade === g))
  const bestGrade = bestGradeIdx >= 0 ? GRADE_ORDER[bestGradeIdx] : 'F'
  const article = bestGrade === 'F' ? 'an' : 'a'
  const gradeHeadline = bestGradeIdx === 0
    ? 'top grade achieved'
    : `no site scores above ${article} ${bestGrade}`

  return (
    <div className="min-h-screen bg-[#0A0A0F]">
      <header className="border-b border-[#1E1E2E] px-8 py-8 max-w-5xl mx-auto">
        <div className="flex items-baseline justify-between gap-4">
          <h1 className="font-mono text-lg text-[#E8E8EC] tracking-tight">AEROSCORE</h1>
          <Link
            to="/methodology"
            className="font-mono text-[10px] text-[#6B6B80] hover:text-[#4A7FA5] uppercase tracking-widest transition-colors"
          >
            Methodology →
          </Link>
        </div>
        <p className="mt-1 text-sm text-[#6B6B80]">
          Agent-readiness index for aerospace documentation ·{' '}
          <a
            href="https://agentdocsspec.com/spec/"
            target="_blank"
            rel="noreferrer"
            className="text-[#4A7FA5] hover:underline"
          >
            AFDocs spec
          </a>
        </p>
      </header>

      <main className="max-w-5xl mx-auto px-8 py-8">
        {/* Headline stats */}
        <div className="grid grid-cols-3 border border-[#1E1E2E] mb-8">
          <StatPanel label="sites with llms.txt">
            <div className="font-mono text-2xl text-[#E8E8EC]">
              {llmsCount} / {sites.length}
            </div>
            <div className="font-mono text-xs text-[#6B6B80] mt-1">sites indexed</div>
          </StatPanel>
          <div className="border-l border-r border-[#1E1E2E]">
            <StatPanel label="best score">
              <div className="font-mono text-2xl text-[#E8E8EC]">
                {bestSite.total_score} / 100
              </div>
              <div className="font-mono text-xs text-[#6B6B80] mt-1">{bestSite.site}</div>
            </StatPanel>
          </div>
          <StatPanel label="grade ceiling">
            <div
              className="font-mono text-2xl"
              style={{ color: GRADE_HEX[bestGrade] ?? '#6B6B80' }}
            >
              {bestGrade}
            </div>
            <div className="font-mono text-xs text-[#6B6B80] mt-1">{gradeHeadline}</div>
          </StatPanel>
        </div>

        {/* Leaderboard table */}
        <table className="w-full text-sm border-collapse">
          <thead>
            <tr className="border-b border-[#1E1E2E]">
              <th className="text-left pb-3 pr-4 w-8 font-mono text-[10px] text-[#6B6B80] uppercase tracking-widest">#</th>
              <th className="text-left pb-3 pr-4 font-mono text-[10px] text-[#6B6B80] uppercase tracking-widest">Site</th>
              <th className="text-left pb-3 pr-6 w-14 font-mono text-[10px] text-[#6B6B80] uppercase tracking-widest">Grade</th>
              <th className="text-left pb-3 pr-4 w-48 font-mono text-[10px] text-[#6B6B80] uppercase tracking-widest">Score</th>
              <th className="text-right pb-3 font-mono text-[10px] text-[#6B6B80] uppercase tracking-widest">Checks</th>
            </tr>
          </thead>
          <tbody>
            {sites.map((site: SiteScore, i: number) => {
              const passes = site.checks.filter(c => c.status === 'pass').length
              const warns  = site.checks.filter(c => c.status === 'warn').length
              const fails  = site.checks.filter(c => c.status === 'fail').length

              return (
                <tr key={site.site} className="border-b border-[#1E1E2E] hover:bg-[#13131A] transition-colors">
                  <td className="py-4 pr-4 font-mono text-xs text-[#6B6B80]">{i + 1}</td>
                  <td className="py-4 pr-4">
                    <Link
                      to={`/site/${encodeURIComponent(site.site)}`}
                      className="font-mono text-sm text-[#E8E8EC] hover:text-[#4A7FA5] transition-colors"
                    >
                      {site.site}
                    </Link>
                  </td>
                  <td className="py-4 pr-6">
                    <ScoreBadge grade={site.grade} size="sm" />
                  </td>
                  <td className="py-4 pr-4">
                    <div className="flex items-center gap-3">
                      <div className="flex-1">
                        <ScoreBar pct={site.percentage} grade={site.grade} />
                      </div>
                      <span className="font-mono text-xs text-[#E8E8EC] w-8 text-right shrink-0">
                        {site.total_score}
                      </span>
                    </div>
                  </td>
                  <td className="py-4 text-right whitespace-nowrap">
                    <span className="font-mono text-xs text-[#22C55E]">{passes}✓</span>
                    <span className="font-mono text-xs text-[#EAB308] ml-2">{warns}⚠</span>
                    <span className="font-mono text-xs text-[#EF4444] ml-2">{fails}✗</span>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </main>
    </div>
  )
}
