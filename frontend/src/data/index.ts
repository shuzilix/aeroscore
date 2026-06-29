import type { SiteScore } from '../types'

import assistDlaMil from '../../../output/assist.dla.mil.json'
import drsFaaGov from '../../../output/drs.faa.gov.json'
import easaEuropaEu from '../../../output/easa.europa.eu_en_document-library.json'
import faaGovRegulations from '../../../output/faa.gov_regulations_policies.json'
import icaoInt from '../../../output/icao.int.json'
import ntrsNasaGov from '../../../output/ntrs.nasa.gov.json'

export const sites: SiteScore[] = [
  assistDlaMil,
  drsFaaGov,
  easaEuropaEu,
  faaGovRegulations,
  icaoInt,
  ntrsNasaGov,
].sort((a, b) => b.total_score - a.total_score) as SiteScore[]
