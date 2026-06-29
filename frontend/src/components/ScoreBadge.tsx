interface Props {
  grade: string;
  size?: 'sm' | 'lg';
}

const GRADE_HEX: Record<string, string> = {
  A: '#22C55E',
  B: '#84CC16',
  C: '#EAB308',
  D: '#F97316',
  F: '#EF4444',
}

export default function ScoreBadge({ grade, size = 'sm' }: Props) {
  const hex = GRADE_HEX[grade] ?? '#6B6B80'
  const dim = size === 'lg' ? 64 : 40
  const fontSize = size === 'lg' ? 26 : 15

  return (
    <div
      style={{
        width: dim,
        height: dim,
        flexShrink: 0,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: '#13131A',
        border: `1px solid ${hex}`,
        borderRadius: 4,
        boxShadow: `0 0 14px ${hex}33, inset 0 0 6px ${hex}11`,
        fontFamily: "'JetBrains Mono', monospace",
        fontSize,
        fontWeight: 700,
        color: hex,
        letterSpacing: '-0.02em',
      }}
    >
      {grade}
    </div>
  )
}
