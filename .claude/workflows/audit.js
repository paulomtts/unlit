export const meta = {
  name: 'audit',
  description: 'Run the three audit axes (domain-correctness, test-quality, parity) against a diff, a PR, a branch or a module: select the checks that apply, audit, verify each finding by trying to refute it, group the confirmed ones and report. Changes no file.',
  phases: [
    { title: 'Select', detail: 'match the files against each check\'s applies-to in .claude/skills/audit/dimensions/' },
    { title: 'Audit', detail: 'one agent per selected axis, applying only the selected checks' },
    { title: 'Verify', detail: 'one agent per finding, trying to refute it' },
    { title: 'Bundle', detail: 'group the confirmed findings by theme for a later fix step; changes nothing' },
  ],
}

const SELECT_SCHEMA = {
  type: 'object',
  properties: {
    selections: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          dimension: { type: 'string', description: 'axis folder name under .claude/skills/audit/dimensions/' },
          checks: {
            type: 'array',
            items: {
              type: 'object',
              properties: {
                id: { type: 'string', description: 'check id of that axis, e.g. TQ1' },
                appliesTo: { type: 'string', description: 'the check\'s applies-to value, copied verbatim from the frontmatter' },
              },
              required: ['id', 'appliesTo'],
            },
            description: 'checks of that axis whose scopes and applies-to match the files',
          },
        },
        required: ['dimension', 'checks'],
      },
    },
    reason: { type: 'string', description: 'required when selections is empty: why no check applies' },
  },
  required: ['selections'],
}

const FINDINGS_SCHEMA = {
  type: 'object',
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string', description: 'unique, prefixed with the check id, e.g. "TQ1: stub-only assert in test_x"' },
          check: { type: 'string', description: 'the check id, e.g. TQ1' },
          file: { type: 'string', description: 'repo-relative path' },
          line: { type: 'integer' },
          what: { type: 'string' },
          fix: { type: 'string', description: 'what a fix would do; this audit does not do it' },
          standard: { type: 'string', description: 'the section of a doc in the checklist\'s standards list, or the check\'s own section of its CHECKLIST.md, that makes this a violation' },
          severity: { type: 'string', enum: ['high', 'medium', 'low'] },
        },
        required: ['id', 'check', 'file', 'what', 'fix', 'standard', 'severity'],
      },
    },
  },
  required: ['findings'],
}

const VERDICT_SCHEMA = {
  type: 'object',
  properties: {
    holds: { type: 'boolean' },
    reasoning: { type: 'string', description: 'why the finding holds against the audited code, or the concrete evidence refuting it' },
  },
  required: ['holds', 'reasoning'],
}

const BUNDLE_SCHEMA = {
  type: 'object',
  properties: {
    bundles: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          name: { type: 'string', description: 'kebab-case bundle name' },
          theme: { type: 'string', description: 'one sentence: what unites these findings' },
          findingIds: { type: 'array', items: { type: 'string' } },
          fixScope: { type: 'string', description: 'one sentence: what a fix would touch' },
        },
        required: ['name', 'theme', 'findingIds', 'fixScope'],
      },
    },
  },
  required: ['bundles'],
}

const SCOPES = ['diff', 'pr', 'branch', 'module']
const SEVERITY_ORDER = { high: 0, medium: 1, low: 2 }
const CLOSING = 'No file was changed; fixing is a separate step.'

const nonEmpty = value => typeof value === 'string' && value.trim() !== ''

const splitGlobs = text => {
  const parts = []
  let depth = 0
  let current = ''
  for (const ch of text) {
    if (ch === '{') depth++
    if (ch === '}') depth--
    if (ch === ',' && depth === 0) {
      parts.push(current)
      current = ''
    } else current += ch
  }
  parts.push(current)
  return parts.map(part => part.trim()).filter(part => part !== '')
}

const globToRegExp = glob => {
  let out = ''
  let depth = 0
  for (let i = 0; i < glob.length; i++) {
    const ch = glob[i]
    if (ch === '*' && glob[i + 1] === '*') {
      i++
      if (glob[i + 1] === '/') {
        i++
        out += '(?:.*/)?'
      } else out += '.*'
    } else if (ch === '*') out += '[^/]*'
    else if (ch === '?') out += '[^/]'
    else if (ch === '{') {
      depth++
      out += '(?:'
    } else if (ch === '}' && depth > 0) {
      depth--
      out += ')'
    } else if (ch === ',' && depth > 0) out += '|'
    else out += ch.replace(/[.+^$()|[\]\\{}]/g, '\\$&')
  }
  return new RegExp(`^${out}$`)
}

const matchesAny = (appliesTo, paths) => {
  const patterns = splitGlobs(appliesTo).map(globToRegExp)
  return paths.some(path => patterns.some(pattern => pattern.test(path)))
}

const params = typeof args === 'string' ? JSON.parse(args) : (args || {})
const scope = params.scope || 'diff'
if (!SCOPES.includes(scope)) {
  throw new Error(`audit: unknown scope "${scope}" (expected one of ${SCOPES.join(', ')})`)
}
if (!nonEmpty(params.root)) {
  throw new Error('audit: args.root is required (the absolute path of the detached audit worktree)')
}
if (scope !== 'module' && !nonEmpty(params.range)) {
  throw new Error(`audit: scope "${scope}" requires args.range (e.g. "main...HEAD" or "<sha>^1 <sha>")`)
}
if (scope === 'module' && !nonEmpty(params.module)) {
  throw new Error('audit: scope "module" requires args.module (e.g. "runs")')
}

const root = params.root
const head = nonEmpty(params.head) ? params.head : 'HEAD'
const base = nonEmpty(params.base) ? params.base : 'main'
const files = Array.isArray(params.files) ? params.files.filter(nonEmpty) : []
const notes = nonEmpty(params.notes) ? `Context from the caller: ${params.notes}\n\n` : ''
const dims = `${root}/.claude/skills/audit/dimensions`
const label =
  scope === 'branch' ? `branch ${params.branch || head} vs ${base}`
  : scope === 'pr' ? `PR #${params.pr ?? 'unknown'}`
  : scope === 'module' ? `module ${params.module}`
  : `diff vs ${base}`

if (!files.length) {
  log(`${label}: no file to audit`)
  return { scope, label, status: 'no-scope', findings: [] }
}
log(`${label}: ${files.length} file(s) at ${head}`)

phase('Select')

const includeGuarded = params.includeGuarded === true
const scopeWord = scope === 'module' ? 'unit' : 'diff'
const selected = await agent(
  `Select which audit checks apply to a list of files. Do not look for findings: this is selection only.\n\n` +
  `List ${dims}/. Each folder is an axis; read only the YAML frontmatter of its CHECKLIST.md. ` +
  `Its checks list gives each check an id, a detection, scopes, an applies-to and sometimes a guard.\n\n` +
  `Select a check when all three hold: (1) its scopes include "${scopeWord}"; (2) it has an applies-to; ` +
  `(3) at least one file below matches it. An applies-to is a glob, which may use {a,b} braces, or several globs ` +
  `joined by ", "; a file matches when it matches any of them. Apply every check that matches, not only the first.\n` +
  (includeGuarded ? '' : 'Skip a check whose detection is mechanical and whose guard is anything other than pending: the guard owns it. ') +
  'Never skip a judgment check for having a guard: its guard holds only a pre-filter, and the rest is still audited. ' +
  'uv.lock selects nothing.\n\n' +
  'Return the selected check ids grouped by axis (the folder name), leaving out an axis with none. ' +
  'Copy each selected check\'s applies-to verbatim into appliesTo. ' +
  'If nothing matches, return an empty selections list and say why in reason.\n\n' +
  `Files (${label}):\n${files.join('\n')}`,
  { phase: 'Select', label: 'select', effort: 'low', schema: SELECT_SCHEMA },
)

if (!selected || !Array.isArray(selected.selections)
  || (!selected.selections.length && !nonEmpty(selected.reason))) {
  log(`${label}: the select agent returned no usable selection`)
  return { scope, label, status: 'selection-failed', findings: [] }
}

const checksFor = new Map()
for (const selection of selected.selections) {
  if (!selection || typeof selection.dimension !== 'string' || !/^[a-z][a-z-]*$/.test(selection.dimension)) continue
  const ids = (Array.isArray(selection.checks) ? selection.checks : [])
    .filter(check => check && typeof check.id === 'string' && /^[A-Z]+[0-9]+$/.test(check.id)
      && nonEmpty(check.appliesTo) && matchesAny(check.appliesTo, files))
    .map(check => check.id)
  if (!ids.length) continue
  const known = checksFor.get(selection.dimension) || []
  checksFor.set(selection.dimension, [...known, ...ids.filter(id => !known.includes(id))])
}
const picks = [...checksFor].map(([dimension, checks]) => ({ dimension, checks }))

if (!picks.length && !selected.selections.length) {
  log(`${label}: no audit check applies to these files (${selected.reason})`)
  return { scope, label, status: 'no-audit-applies', findings: [] }
}
if (!picks.length) {
  log(`${label}: none of the selected checks has an applies-to that matches a file`)
  return { scope, label, status: 'selection-failed', findings: [] }
}
log(`Selected: ${picks.map(p => `${p.dimension}[${p.checks.join(',')}]`).join(', ')}`)

phase('Audit')

const scopeFraming = scope === 'module'
  ? `There is no diff: this is a pass over the whole of ${label}. Treat every listed file as in scope and follow ` +
    'each check\'s own procedure; where a check says to look across the repository, do so.'
  : `Read the diff with \`git -C ${root} diff ${params.range} --\` (add paths after -- to narrow it). ` +
    'Report only what this diff makes wrong or newly wrong; read the surrounding files too, since a hunk alone is ' +
    'not enough to judge.'

const auditPrompt = dimension =>
  `Apply only these checks: ${checksFor.get(dimension).join(', ')}, from ${dims}/${dimension}/CHECKLIST.md, ` +
  `calibrated by ${dims}/${dimension}/examples.md. Ignore the axis's other checks.\n\n` +
  notes +
  `${root} is a detached checkout of ${head}; read it and change nothing in it. Your own working directory is an ` +
  `isolated worktree. Before you run or change any code, run \`git checkout --detach "$(git -C ${root} rev-parse HEAD)"\` ` +
  'there, and do every test run, trace and mutation in that worktree, never in ' + root + '.\n\n' +
  `${scopeFraming}\n\nFiles:\n${files.join('\n')}\n\n` +
  'Rules:\n' +
  '- Follow each check\'s **Confirm by:** before you report, and drop what its **Not a finding:** list covers.\n' +
  '- In standard, cite a section of a doc in the checklist\'s standards list, or the check\'s own section of the CHECKLIST.md.\n' +
  '- Take severity from the check\'s **Severity:** line: high, medium or low.\n' +
  `- Never edit a file in ${root}: \`git -C ${root} status --porcelain\` prints nothing after you. A Confirm-by step ` +
  'that edits a file to run a test does it in your own worktree and undoes it there.\n' +
  '- A finding against a recording in tests/recordings/ is reported, never fixed.\n' +
  '- Fix nothing: in fix, say what a fix would do.\n' +
  '- Set check to the check id, and start each id with it, e.g. "TQ1: ...". Ids are unique.'

const verifyPrompt = (dimension, finding) =>
  `Try hard to refute one finding of the ${dimension} audit.\n\n` +
  notes +
  `${root} is a detached checkout of ${head}: change nothing in it. Your own working directory is an isolated ` +
  `worktree; run \`git checkout --detach "$(git -C ${root} rev-parse HEAD)"\` there before you run any test or ` +
  `trace, and run everything there. Read: the code at ` +
  `${finding.file}${finding.line ? ':' + finding.line : ''} and what calls it; the check's **Not a finding:** list in ` +
  `${dims}/${dimension}/CHECKLIST.md and ${dims}/${dimension}/examples.md; the rows of ` +
  `${root}/docs/project/engine-test-map/ and the entries of ${root}/docs/project/engine-deviations.md that may ` +
  'already account for it; and any test that already disproves it.\n\n' +
  `Finding ${finding.id} [${finding.severity}]:\n${finding.what}\n` +
  `Standard: ${finding.standard || 'n/a'}\nProposed fix (not done): ${finding.fix}\n\n` +
  `Set holds to true only when the finding is real on ${head}; otherwise false, with the evidence that refutes it.`

const unaudited = []
const results = await pipeline(
  picks.map(p => p.dimension),
  dimension => agent(auditPrompt(dimension), { phase: 'Audit', label: `audit:${dimension}`, schema: FINDINGS_SCHEMA, isolation: 'worktree' })
    .catch(error => {
      log(`audit:${dimension} failed: ${error?.message || error}`)
      return null
    }),
  (audited, dimension) => {
    if (!audited || !Array.isArray(audited.findings)) {
      unaudited.push(dimension)
      return []
    }
    return parallel(audited.findings.filter(Boolean).map(finding => () =>
      agent(verifyPrompt(dimension, finding), { phase: 'Verify', label: `verify:${finding.id}`, schema: VERDICT_SCHEMA, isolation: 'worktree' })
        .catch(error => {
          log(`verify:${finding.id} failed: ${error?.message || error}`)
          return null
        })
        .then(verdict => ({ ...finding, dimension, verdict: verdict || null })),
    ))
  },
)

const checked = (results || []).flat().filter(Boolean)
const findings = checked.filter(f => f.verdict && f.verdict.holds === true)
const refuted = checked.filter(f => f.verdict && f.verdict.holds === false)
const unverified = checked.filter(f => !f.verdict || typeof f.verdict.holds !== 'boolean')
findings.sort((a, b) => (SEVERITY_ORDER[a.severity] ?? 9) - (SEVERITY_ORDER[b.severity] ?? 9))
const seen = new Map()
for (const f of findings) {
  const count = (seen.get(f.id) || 0) + 1
  seen.set(f.id, count)
  if (count > 1) f.id = `${f.id} #${count}`
}
log(`${findings.length} confirmed, ${refuted.length} refuted, ${unverified.length} unverified`)

const where = f => `${f.file}${f.line ? ':' + f.line : ''}`
const findingBlock = f =>
  `### ${f.id} [${f.severity}] (${f.dimension})\n` +
  `**Where:** ${where(f)}\n` +
  `**What:** ${f.what}\n` +
  `**Standard:** ${f.standard || 'n/a'}\n` +
  `**Fix:** ${f.fix}\n` +
  `**Verified:** ${f.verdict && f.verdict.reasoning ? f.verdict.reasoning : 'UNVERIFIED: the verifier gave no verdict'}\n`

const render = bundles => [
  `# Audit — ${label}`,
  '',
  `${findings.length} confirmed, ${refuted.length} refuted, ${unverified.length} unverified; ` +
  `axes run: ${picks.map(p => p.dimension).join(', ')}.`,
  ...(complete ? [] : ['INCOMPLETE: this is not a pass; an axis was not audited or a finding was not verified.']),
  ...(unaudited.length ? [`Not audited (the audit agent returned nothing): ${unaudited.join(', ')}.`] : []),
  '',
  ...findings.map(findingBlock),
  ...(bundles
    ? ['## Bundles', '', ...bundles.map(b => `- **${b.name}**: ${b.theme} (${b.findingIds.join(', ')}). Fix scope: ${b.fixScope}`), '']
    : []),
  ...(unverified.length
    ? ['## Unverified', '', ...unverified.map(f => findingBlock(f)), '']
    : []),
  CLOSING,
].join('\n')

const result = { scope, label, head, selected: picks, findings, refuted, unverified, unaudited }

const complete = !unaudited.length && !unverified.length

if (!findings.length) {
  return { ...result, status: complete ? 'clean' : 'incomplete', bundles: null, report: render(null) }
}

phase('Bundle')

const bundling = await agent(
  `Group these confirmed audit findings of ${label} by theme, for a fix step the maintainer may choose later. ` +
  'Change no file and fix nothing. Rules: a high finding that sends something off the machine or loses state gets ' +
  'a bundle of its own; group the rest by the seam a fix would touch; every finding id goes in exactly one bundle. ' +
  'Name each bundle in kebab-case, give its theme in one sentence, and in fixScope say in one sentence what a fix ' +
  `would touch.\n\nFindings:\n\n${findings.map(findingBlock).join('\n')}`,
  { phase: 'Bundle', label: 'bundle', effort: 'low', schema: BUNDLE_SCHEMA },
).catch(error => {
  log(`bundle failed: ${error?.message || error}`)
  return null
})

const confirmedIds = new Set(findings.map(f => f.id))
const placed = new Set()
const bundles = []
for (const b of (Array.isArray(bundling?.bundles) ? bundling.bundles : [])) {
  if (!b) continue
  const ids = []
  for (const id of (Array.isArray(b.findingIds) ? b.findingIds : [])) {
    if (!confirmedIds.has(id) || placed.has(id)) continue
    placed.add(id)
    ids.push(id)
  }
  if (ids.length) {
    bundles.push({ name: String(b.name || 'bundle'), theme: String(b.theme || ''), findingIds: ids, fixScope: String(b.fixScope || '') })
  }
}
const missing = findings.map(f => f.id).filter(id => !placed.has(id))
if (missing.length) {
  const left = bundles.find(b => b.name === 'unbundled')
  if (left) left.findingIds.push(...missing)
  else bundles.push({ name: 'unbundled', theme: 'findings the bundle step left out', findingIds: missing, fixScope: 'decided when a fix is chosen' })
}
log(`${bundles.length} bundle(s)`)

return { ...result, status: complete ? 'reported' : 'incomplete', bundles, report: render(bundles) }
