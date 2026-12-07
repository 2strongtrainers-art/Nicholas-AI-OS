import http from 'node:http'
import fs from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'
import { chromium } from 'playwright-core'

const require = createRequire(import.meta.url)
const root = path.resolve(process.argv[2]), output = path.resolve(process.argv[3] || '/tmp/trivalley-coaching-qa')
fs.mkdirSync(output, { recursive: true })
const assert = (condition, message) => { if (!condition) throw Error(message) }
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml' }
const server = http.createServer((req, res) => {
  const file = path.resolve(root, '.' + new URL(req.url, 'http://localhost').pathname.replace(/\/$/, '/index.html'))
  if (!file.startsWith(root + path.sep) || !fs.existsSync(file)) { res.writeHead(404); res.end(); return }
  res.setHeader('Content-Type', types[path.extname(file)] || 'application/octet-stream'); fs.createReadStream(file).pipe(res)
})
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve))
const url = process.env.TV_LIVE_URL || `http://127.0.0.1:${server.address().port}/`
let browser
try {
  browser = await chromium.launch({ headless: true, ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}), args: ['--no-sandbox'] })
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 })
  const page = await context.newPage(), errors = [], mutations = []
  page.setDefaultTimeout(15000)
  page.on('pageerror', error => errors.push(error.message))
  page.on('request', request => { if (!['GET', 'HEAD'].includes(request.method())) mutations.push(request.method() + ' ' + request.url()) })
  await context.addInitScript(() => { localStorage.setItem('tv_daily_verse_enabled_v1', 'false') })
  await page.goto(url + '#/home', { waitUntil: 'networkidle' })
  await page.locator('[data-testid="tv-coaching-card"]').waitFor()
  await page.getByRole('button', { name: 'Connect my training to coaching', exact: true }).click()
  await page.locator('[data-testid="tv-coaching-page"]').waitFor()
  assert(await page.getByRole('link', { name: 'Explore online coaching', exact: true }).getAttribute('href') === 'https://www.trivalley.fit/coaching', 'Existing coaching destination changed')
  await page.locator('#tv-coaching-focus').selectOption('Strength alongside my other activities')
  await page.getByRole('button', { name: 'Save my focus', exact: true }).click()
  assert(await page.evaluate(() => JSON.parse(localStorage.getItem('gym_state_v1')).tvCoachingFocus) === 'Strength alongside my other activities', 'Focus was not saved')
  await page.getByRole('button', { name: 'Replace draft with latest training summary', exact: true }).click()
  const draft = page.locator('#tv-coaching-draft')
  assert((await draft.inputValue()).includes('Strength alongside'), 'Saved focus missing from reviewed draft')
  await draft.fill('My reviewed check-in. Please help me plan around running.')
  await page.screenshot({ path: path.join(output, 'coaching-mobile.png'), fullPage: true })
  for (const width of [320, 390, 1280]) {
    await page.setViewportSize({ width, height: 844 })
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 2), 'Coaching page overflow at ' + width)
  }
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto(url + '#/settings', { waitUntil: 'networkidle' })
  const before = await page.evaluate(() => localStorage.getItem('gym_state_v1'))
  const backup = await page.evaluate(async () => {
    const state = JSON.parse(localStorage.getItem('gym_state_v1'))
    const bytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(JSON.stringify(state)))
    const sha256 = [...new Uint8Array(bytes)].map(n => n.toString(16).padStart(2, '0')).join('')
    return JSON.stringify({ format: 'trivalley-fit-workout-backup', version: 1, exportedAt: new Date().toISOString(), sha256, state })
  })
  const chooser = page.getByLabel('Choose a backup to check without restoring', { exact: true })
  await chooser.setInputFiles({ name: 'synthetic-backup.json', mimeType: 'application/json', buffer: Buffer.from(backup) })
  await page.getByText('File readable · checksum passed', { exact: true }).waitFor()
  assert(await page.evaluate(() => localStorage.getItem('gym_state_v1')) === before, 'Read-only backup check changed live records')
  await page.screenshot({ path: path.join(output, 'backup-check-mobile.png'), fullPage: true })
  const corrupt = JSON.parse(backup); corrupt.state.unit = corrupt.state.unit === 'lb' ? 'kg' : 'lb'
  await chooser.setInputFiles({ name: 'corrupt-backup.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(corrupt)) })
  await page.getByRole('alert').filter({ hasText: 'checksum mismatch' }).waitFor()
  assert(await page.evaluate(() => localStorage.getItem('gym_state_v1')) === before, 'Rejected backup changed live records')
  await page.evaluate(() => {
    const state = JSON.parse(localStorage.getItem('gym_state_v1')), now = Date.now()
    state.active = { id: 'qa-active', d: new Date().toLocaleDateString('en-CA'), start: now, unit: 'lb', name: 'Synthetic quick-log session', cur: 0,
      entries: [{ id: '0294', asked: true, target: { mode: 'reps', loadRequired: true }, sets: [{ w: 20, r: 8, done: false }, { w: 20, r: 8, done: false }] }] }
    state.tvQuickLog = false; state.sound = false
    localStorage.setItem('gym_state_v1', JSON.stringify(state))
  })
  await page.goto(url + '#/workout', { waitUntil: 'networkidle' }); await page.reload({ waitUntil: 'networkidle' })
  await page.locator('[data-testid="tv-quick-mode"]').click()
  await page.locator('[data-testid="tv-quick-log-card"]').waitFor()
  const weight = page.getByLabel(/Quick log .*set 1, Weight/)
  await weight.fill('25')
  await page.getByLabel(/Quick log .*set 1, Reps/).fill('9')
  await page.locator('[data-testid="tv-quick-log"]').click()
  await page.getByRole('heading', { name: /set 2$/ }).waitFor()
  let active = await page.evaluate(() => JSON.parse(localStorage.getItem('gym_state_v1')).active)
  assert(active.entries[0].sets[0].done && active.entries[0].sets[0].w === 25 && active.entries[0].sets[0].r === 9, 'Quick log did not save performed values')
  assert(!active.entries[0].sets[1].done, 'Quick log completed an unperformed set')
  await page.getByRole('button', { name: 'Use values from my previous performed set', exact: true }).click()
  active = await page.evaluate(() => JSON.parse(localStorage.getItem('gym_state_v1')).active)
  assert(active.entries[0].sets[1].w === 25 && active.entries[0].sets[1].r === 9 && !active.entries[0].sets[1].done, 'Copying values changed completion status')
  await page.getByLabel(/Quick log .*set 2, Reps/).fill('0')
  assert(await page.locator('[data-testid="tv-quick-log"]').isDisabled(), 'Empty performed set could be credited')
  await page.getByLabel(/Quick log .*set 2, Reps/).fill('8')
  await page.screenshot({ path: path.join(output, 'quick-log-mobile.png'), fullPage: true })
  await page.getByRole('button', { name: 'View or correct all sets', exact: true }).click()
  await page.locator('[data-testid="tv-poster-set"]').first().click()
  active = await page.evaluate(() => JSON.parse(localStorage.getItem('gym_state_v1')).active)
  assert(!active.entries[0].sets[0].done, 'Original all-set correction path stopped working')
  const axe = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8'), audits = []
  for (const route of ['coaching', 'settings', 'workout']) {
    await page.goto(url + '#/' + route, { waitUntil: 'networkidle' })
    await page.addScriptTag({ content: axe })
    const violations = await page.evaluate(async () => (await axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] } })).violations.map(v => ({ id: v.id, impact: v.impact, nodes: v.nodes.map(n => n.target) })))
    audits.push({ route, violations })
  }
  fs.writeFileSync(path.join(output, 'accessibility.json'), JSON.stringify(audits, null, 2))
  assert(audits.every(a => a.violations.length === 0), 'Accessibility violations: ' + JSON.stringify(audits))
  assert(errors.length === 0, 'Browser errors: ' + JSON.stringify(errors))
  assert(mutations.length === 0, 'Unexpected network writes: ' + JSON.stringify(mutations))
  const receipt = { status: 'PASS', scope: 'compiled app; mobile Chromium; synthetic local records', verified: ['coaching route and saved focus', 'reviewed draft', 'backup valid/corrupt files leave records unchanged', 'quick log saves actual values one set at a time', 'previous-value copy never completes a set', 'invalid set rejected', 'original correction path', '320/390/1280px layout', 'three WCAG AA automated route checks', 'zero network writes'], physicalIPhone: 'unverified' }
  fs.writeFileSync(path.join(output, 'receipt.json'), JSON.stringify(receipt, null, 2))
  console.log(JSON.stringify(receipt))
} finally { if (browser) await browser.close(); await new Promise(resolve => server.close(resolve)) }
