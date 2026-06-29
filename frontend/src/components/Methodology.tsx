import { Link } from 'react-router-dom'

const GRADE_HEX: Record<string, string> = {
  A: '#22C55E',
  B: '#84CC16',
  C: '#EAB308',
  D: '#F97316',
  F: '#EF4444',
}

function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <div className="font-mono text-[10px] text-[#6B6B80] uppercase tracking-widest mb-4 pt-8 border-t border-[#1E1E2E]">
      {children}
    </div>
  )
}

function TH({ children, right }: { children?: React.ReactNode; right?: boolean }) {
  return (
    <th className={`py-2 px-3 font-mono text-[10px] text-[#6B6B80] uppercase tracking-widest bg-[#13131A] ${right ? 'text-right' : 'text-left'}`}>
      {children}
    </th>
  )
}

function StatusDot({ status }: { status: 'pass' | 'warn' | 'fail' | 'na' }) {
  const colors = { pass: '#22C55E', warn: '#EAB308', fail: '#EF4444', na: '#6B6B80' }
  return <span style={{ color: colors[status], fontSize: 9 }}>●</span>
}

const CHECKS = [
  { n: 1,  id: 'auth-gate-detection',    category: 'Authentication',         desc: 'Can agents access content without login?',              pts: 20 },
  { n: 2,  id: 'llms-txt-exists',         category: 'Content Discoverability', desc: 'llms.txt present at root or /docs?',                    pts: 10 },
  { n: 3,  id: 'llms-txt-size',           category: 'Content Discoverability', desc: 'Under 50K chars (fits in one agent fetch)?',            pts: 5  },
  { n: 4,  id: 'llms-txt-links-resolve',  category: 'Content Discoverability', desc: 'All links in llms.txt resolve?',                        pts: 5  },
  { n: 5,  id: 'rendering-strategy',      category: 'Rendering',              desc: 'Server-side content, not an SPA shell?',                pts: 15 },
  { n: 6,  id: 'page-size-html',          category: 'Page Size',              desc: 'Post-conversion markdown content under 50K chars?',     pts: 15 },
  { n: 7,  id: 'markdown-url-support',    category: 'Markdown Availability',  desc: '.md URL variants return valid markdown?',               pts: 10 },
  { n: 8,  id: 'http-status-codes',       category: 'URL Stability',          desc: 'Missing pages return 404, not soft 404?',               pts: 3  },
  { n: 9,  id: 'redirect-behavior',       category: 'URL Stability',          desc: 'HTTP→HTTPS redirect in one permanent hop?',             pts: 2  },
  { n: 10, id: 'cache-header-hygiene',    category: 'Observability',          desc: 'Cache-Control headers allow efficient re-fetching?',    pts: 5  },
  { n: 11, id: 'pdf-heaviness',           category: 'Aerospace Extension',    desc: 'Less than 30% of doc links are PDFs?',                  pts: 10, aero: true },
]

const CRITERIA: { id: string; pass: string; warn: string; fail: string; na?: string }[] = [
  { id: 'auth-gate-detection',   pass: 'Root + 3 sampled deep pages freely accessible', warn: 'Root accessible but ≥1 deep page is gated', fail: 'Root itself is gated or unreachable' },
  { id: 'llms-txt-exists',       pass: 'Found at /llms.txt, origin root, or /docs/llms.txt', warn: 'Found only via cross-host redirect', fail: 'Not found at any candidate location' },
  { id: 'llms-txt-size',         pass: '< 50,000 chars', warn: '50,000 – 100,000 chars', fail: '> 100,000 chars', na: 'No llms.txt found' },
  { id: 'llms-txt-links-resolve',pass: '100% of sampled links resolve (up to 20)', warn: '90 – 99% resolve', fail: '< 90% resolve', na: 'No llms.txt or no absolute links' },
  { id: 'rendering-strategy',    pass: '≥ 1,000 prose chars + ≥ 2 headings/paragraphs', warn: 'Content present but sparse structure', fail: 'SPA shell detected with < 500 visible chars' },
  { id: 'page-size-html',        pass: 'Markdown conversion < 50,000 chars', warn: '50,000 – 100,000 chars', fail: '> 100,000 chars' },
  { id: 'markdown-url-support',  pass: 'All 3 probed .md URLs return valid markdown', warn: '≥ 1 of 3 works', fail: '0 of 3 work', na: 'No internal links found to probe' },
  { id: 'http-status-codes',     pass: 'Non-existent path returns HTTP 404', warn: 'Returns redirect (301/302/307/308)', fail: 'Returns 2xx — soft 404 detected' },
  { id: 'redirect-behavior',     pass: '301 or 308 redirect, single hop, HTTPS destination', warn: '302/307 (temporary) or multi-hop', fail: 'No redirect, non-HTTPS destination, or unreachable' },
  { id: 'cache-header-hygiene',  pass: 'Cache-Control with max-age ≥ 3600s', warn: 'ETag or Last-Modified only (conditional validators)', fail: 'No cache headers at all, or no-store directive' },
  { id: 'pdf-heaviness',         pass: '< 30% of doc links are PDFs', warn: '30 – 60% are PDFs', fail: '≥ 60% are PDFs', na: 'Fewer than 5 doc links found' },
]

const CATEGORIES = [
  { category: 'Authentication',         checks: ['auth-gate-detection'],                                              pts: 20 },
  { category: 'Content Discoverability',checks: ['llms-txt-exists', 'llms-txt-size', 'llms-txt-links-resolve'],      pts: 20 },
  { category: 'Rendering Strategy',     checks: ['rendering-strategy'],                                               pts: 15 },
  { category: 'Page Size',              checks: ['page-size-html'],                                                   pts: 15 },
  { category: 'Aerospace Extension',    checks: ['pdf-heaviness'],                                                    pts: 10 },
  { category: 'Markdown Availability',  checks: ['markdown-url-support'],                                             pts: 10 },
  { category: 'URL Stability',          checks: ['http-status-codes', 'redirect-behavior'],                           pts: 5  },
  { category: 'Observability',          checks: ['cache-header-hygiene'],                                             pts: 5  },
]

const GRADES = [
  { grade: 'A', range: '85 – 100', meaning: 'Agent-ready. Minimal friction for AI consumers.' },
  { grade: 'B', range: '70 – 84',  meaning: 'Mostly accessible. Some gaps but agents can work with it.' },
  { grade: 'C', range: '50 – 69',  meaning: 'Significant friction. Agents will frequently fall back on training data.' },
  { grade: 'D', range: '30 – 49',  meaning: 'Poor. Agents have limited reliable access paths.' },
  { grade: 'F', range: '0 – 29',   meaning: 'Agent-hostile. Auth-gated, PDF-only, or client-rendered with no alternatives.' },
]

const DEFERRED = [
  { id: 'page-size-markdown',           reason: 'Most aerospace sites serve no markdown — check returns N/A universally' },
  { id: 'content-negotiation',          reason: 'Same as above' },
  { id: 'markdown-content-parity',      reason: 'Depends on markdown availability' },
  { id: 'markdown-code-fence-validity', reason: 'Depends on markdown availability' },
  { id: 'llms-txt-directive-html',      reason: 'Heuristic detection is complex; deferred until eval engine is stable' },
  { id: 'llms-txt-directive-md',        reason: 'Depends on markdown availability' },
  { id: 'llms-txt-coverage',            reason: 'Requires sitemap crawling — significant added complexity' },
  { id: 'tabbed-content-serialization', reason: 'Heuristic; lower priority for regulatory doc sites' },
  { id: 'section-header-quality',       reason: 'Heuristic; depends on tabbed content check' },
  { id: 'content-start-position',       reason: 'Heuristic; adds complexity without clear aerospace-specific value in v1' },
  { id: 'document-currency-check',      reason: 'Aerospace extension — can you determine revision date from URL/metadata? Hard to automate reliably' },
  { id: 'multi-jurisdiction-fragmentation', reason: 'Aerospace extension — does the site cross-reference FAA/EASA/ICAO equivalents? Manual observation for now' },
]

const LIMITATIONS = [
  'Sample size is small. 6 sites is enough to show variance and make the methodology credible, but not enough to make statistical claims about the aerospace documentation ecosystem.',
  'Scores are point-in-time. Sites change. A score from June 2026 may not reflect the site in September 2026 — monthly re-scoring is planned.',
  'PDF-heaviness is a proxy. We measure whether documents are served as PDFs, not whether agents can extract useful content from them. Some PDFs are well-structured; some HTML pages are worse.',
  'The spec targets coding agents, not all AI use cases. AeroScore inherits this scope — we\'re measuring agent-readiness for real-time documentation fetch during engineering workflows.',
  'Auth detection uses heuristics. Login form detection and SSO redirect matching can produce false positives on sites with login-optional content.',
  'Root-URL scoring creates optimism bias for hybrid SSR/SPA sites. rendering-strategy and page-size-html are evaluated at the site root. Sites like NTRS serve real SSR content at root but an SPA shell on deep doc paths.',
]

export default function Methodology() {
  return (
    <div className="min-h-screen bg-[#0A0A0F]">
      <header className="border-b border-[#1E1E2E] px-8 pt-6 pb-8 max-w-5xl mx-auto">
        <Link
          to="/"
          className="font-mono text-[10px] text-[#6B6B80] hover:text-[#E8E8EC] uppercase tracking-widest mb-6 inline-block transition-colors"
        >
          ← AEROSCORE
        </Link>
        <h1 className="font-mono text-2xl text-[#E8E8EC] tracking-tight">SCORING METHODOLOGY</h1>
        <p className="font-mono text-xs text-[#6B6B80] mt-2">AeroScore v1 · Last updated June 29, 2026</p>
      </header>

      <main className="max-w-5xl mx-auto px-8 py-8">

        {/* Foundation */}
        <SectionLabel>Foundation</SectionLabel>
        <p className="text-sm text-[#6B6B80] leading-relaxed max-w-2xl">
          AeroScore is built on the open-source{' '}
          <a href="https://agentdocsspec.com/spec/" target="_blank" rel="noreferrer" className="text-[#4A7FA5] hover:underline">
            Agent-Friendly Documentation Spec
          </a>{' '}
          (AFDocs) by Dachary Carey —{' '}
          <a href="https://github.com/agent-ecosystem/agent-docs-spec" target="_blank" rel="noreferrer" className="text-[#4A7FA5] hover:underline">
            v0.5.1
          </a>
          , 23 checks across 7 categories. V1 implements 10 AFDocs checks selected for full automation, plus 1 aerospace-specific extension.
          Checks requiring markdown availability or sitemap crawling are deferred to v2.
        </p>

        {/* V1 Checks */}
        <SectionLabel>V1 Checks — 11 total, 100 points</SectionLabel>
        <table className="w-full text-sm border-collapse border border-[#1E1E2E]">
          <thead>
            <tr className="border-b border-[#1E1E2E]">
              <TH>#</TH>
              <TH>Check ID</TH>
              <TH>Category</TH>
              <TH>What it tests</TH>
              <TH right>Pts</TH>
            </tr>
          </thead>
          <tbody>
            {CHECKS.map(c => (
              <tr
                key={c.id}
                className={`border-b border-[#1E1E2E] ${c.aero ? 'border-l-2 border-l-[#4A7FA5]' : ''}`}
              >
                <td className="py-3 px-3 font-mono text-xs text-[#6B6B80]">{c.n}</td>
                <td className="py-3 px-3 font-mono text-xs text-[#6B6B80] whitespace-nowrap">{c.id}</td>
                <td className="py-3 px-3 text-xs text-[#6B6B80] whitespace-nowrap">
                  {c.aero
                    ? <span className="text-[#4A7FA5]">{c.category}</span>
                    : c.category}
                </td>
                <td className="py-3 px-3 text-sm text-[#E8E8EC]">{c.desc}</td>
                <td className="py-3 px-3 font-mono text-xs text-[#E8E8EC] text-right">{c.pts}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="font-mono text-[10px] text-[#4A7FA5] mt-2">
          ▌ left border = aerospace-specific extension (not in AFDocs base spec)
        </p>

        {/* Pass / Warn / Fail Criteria */}
        <SectionLabel>Pass / Warn / Fail Criteria</SectionLabel>
        <table className="w-full text-sm border-collapse border border-[#1E1E2E]">
          <thead>
            <tr className="border-b border-[#1E1E2E]">
              <TH>Check ID</TH>
              <TH><StatusDot status="pass" /> Pass</TH>
              <TH><StatusDot status="warn" /> Warn</TH>
              <TH><StatusDot status="fail" /> Fail</TH>
              <TH><StatusDot status="na" /> N/A</TH>
            </tr>
          </thead>
          <tbody>
            {CRITERIA.map(c => (
              <tr key={c.id} className="border-b border-[#1E1E2E] align-top">
                <td className="py-3 px-3 font-mono text-xs text-[#6B6B80] whitespace-nowrap">{c.id}</td>
                <td className="py-3 px-3 text-xs text-[#6B6B80]">{c.pass}</td>
                <td className="py-3 px-3 text-xs text-[#6B6B80]">{c.warn}</td>
                <td className="py-3 px-3 text-xs text-[#6B6B80]">{c.fail}</td>
                <td className="py-3 px-3 text-xs text-[#6B6B80]">{c.na ?? '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>

        {/* Point Allocation */}
        <SectionLabel>Point Allocation by Category</SectionLabel>
        <table className="w-full text-sm border-collapse border border-[#1E1E2E]">
          <thead>
            <tr className="border-b border-[#1E1E2E]">
              <TH>Category</TH>
              <TH>Checks</TH>
              <TH right>Total Pts</TH>
            </tr>
          </thead>
          <tbody>
            {CATEGORIES.map(c => (
              <tr key={c.category} className="border-b border-[#1E1E2E]">
                <td className="py-3 px-3 text-sm text-[#E8E8EC] whitespace-nowrap">{c.category}</td>
                <td className="py-3 px-3 font-mono text-xs text-[#6B6B80]">
                  {c.checks.join(', ')}
                </td>
                <td className="py-3 px-3 font-mono text-sm text-[#E8E8EC] text-right">{c.pts}</td>
              </tr>
            ))}
            <tr className="border-t-2 border-[#1E1E2E] bg-[#13131A]">
              <td className="py-3 px-3 font-mono text-xs text-[#6B6B80] uppercase tracking-widest" colSpan={2}>Total</td>
              <td className="py-3 px-3 font-mono text-sm text-[#E8E8EC] text-right">100</td>
            </tr>
          </tbody>
        </table>

        {/* Grade Scale */}
        <SectionLabel>Grade Scale</SectionLabel>
        <table className="w-full text-sm border-collapse border border-[#1E1E2E]">
          <thead>
            <tr className="border-b border-[#1E1E2E]">
              <TH>Grade</TH>
              <TH>Score Range</TH>
              <TH>Meaning</TH>
            </tr>
          </thead>
          <tbody>
            {GRADES.map(g => (
              <tr key={g.grade} className="border-b border-[#1E1E2E]">
                <td className="py-3 px-3 font-mono text-lg font-bold" style={{ color: GRADE_HEX[g.grade] }}>
                  {g.grade}
                </td>
                <td className="py-3 px-3 font-mono text-xs text-[#E8E8EC] whitespace-nowrap">{g.range}</td>
                <td className="py-3 px-3 text-sm text-[#6B6B80]">{g.meaning}</td>
              </tr>
            ))}
          </tbody>
        </table>

        {/* Weighting Rationale */}
        <SectionLabel>Weighting Rationale</SectionLabel>
        <div className="space-y-4 max-w-2xl">
          <p className="text-sm text-[#6B6B80] leading-relaxed">
            <span className="text-[#E8E8EC]">Authentication is weighted heaviest (20 pts)</span> because an auth-gated
            site produces zero agent-accessible content regardless of how well everything else is implemented.
          </p>
          <p className="text-sm text-[#6B6B80] leading-relaxed">
            <span className="text-[#E8E8EC]">Content discoverability is equally weighted (20 pts)</span> because the
            AFDocs spec's own empirical finding was that llms.txt was the single highest-impact factor for agent navigation.
          </p>
          <p className="text-sm text-[#6B6B80] leading-relaxed">
            <span className="text-[#E8E8EC]">Rendering strategy and page size (15 pts each)</span> represent silent
            failures — agents receive degraded or zero content with no error signal. SPA shells and bloated pages both
            degrade agent performance invisibly.
          </p>
          <p className="text-sm text-[#6B6B80] leading-relaxed">
            <span className="text-[#E8E8EC]">The aerospace extension (10 pts)</span> captures PDF-heaviness, which is
            the domain-specific failure mode not covered by the base spec. FAA, EASA, and ICAO serve the majority of
            regulatory content as PDFs — which lose formatting on extraction, make tables ambiguous, and break
            cross-references.
          </p>
          <p className="font-mono text-[10px] text-[#6B6B80] mt-2">
            Note: Weights are v1 defaults. Will revisit after scoring all target sites and observing actual score distribution.
          </p>
        </div>

        {/* Limitations */}
        <SectionLabel>Limitations & Honest Caveats</SectionLabel>
        <ul className="space-y-3 max-w-2xl">
          {LIMITATIONS.map((l, i) => (
            <li key={i} className="flex gap-3 text-sm text-[#6B6B80] leading-relaxed">
              <span className="font-mono text-[#1E1E2E] shrink-0 mt-0.5">—</span>
              {l}
            </li>
          ))}
        </ul>

        {/* Deferred to V2 */}
        <SectionLabel>Deferred to V2</SectionLabel>
        <table className="w-full text-sm border-collapse border border-[#1E1E2E]">
          <thead>
            <tr className="border-b border-[#1E1E2E]">
              <TH>Check ID</TH>
              <TH>Reason deferred</TH>
            </tr>
          </thead>
          <tbody>
            {DEFERRED.map(d => (
              <tr key={d.id} className="border-b border-[#1E1E2E]">
                <td className="py-2.5 px-3 font-mono text-xs text-[#6B6B80] whitespace-nowrap">{d.id}</td>
                <td className="py-2.5 px-3 text-xs text-[#6B6B80]">{d.reason}</td>
              </tr>
            ))}
          </tbody>
        </table>

        <div className="h-16" />
      </main>
    </div>
  )
}
