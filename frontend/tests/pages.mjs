// Signs in to a running server and opens its main pages in a real browser. Fails when one
// renders blank or a script on it breaks, which building the bundle cannot tell us.
// usage: SMOKE_EMAIL=... SMOKE_PASSWORD=... node tests/pages.mjs http://localhost:3334
import { chromium } from 'playwright-core'

const base = process.argv[2]
const { SMOKE_EMAIL, SMOKE_PASSWORD, SMOKE_CHROME } = process.env
const paths = [
  '/printers/1/control/',
  '/printers/1/terminal/',
  '/printers/wizard/',
  '/printers/wizard/link/klipper/',
  '/print_history/',
  '/stats/',
  '/g_code_folders/cloud/',
  '/printer_events/',
  '/user_preferences/general/',
  '/user_preferences/personalization/',
  '/tunnels/new/?app=smoke',
]
const brokenScript = /(Type|Reference|Syntax|Range)Error|ChunkLoadError|dynamically imported module/
const offline = /Failed to fetch/

const browser = await chromium.launch(
  SMOKE_CHROME ? { executablePath: SMOKE_CHROME } : { channel: 'chrome' }
)
const context = await browser.newContext()
const signIn = await context.newPage()
await signIn.goto(`${base}/accounts/login/`)
await signIn.fill('input[name=login]', SMOKE_EMAIL)
await signIn.fill('input[name=password]', SMOKE_PASSWORD)
await signIn.press('input[name=password]', 'Enter')
await signIn.waitForURL((url) => !url.pathname.startsWith('/accounts/'))

const check = async (path) => {
  const problems = []
  const page = await context.newPage()
  page.on('pageerror', (error) => problems.push(String(error)))
  page.on('console', (message) => {
    const text = message.text()
    if (message.type() === 'error' && brokenScript.test(text) && !offline.test(text)) problems.push(text)
  })
  const response = await page.goto(base + path)
  if (!response.ok()) problems.push(`served ${response.status()}`)
  await page
    .waitForFunction(() => document.querySelector('main')?.innerText.trim().length > 50, null, {
      timeout: 15000,
    })
    .catch(() => problems.push('rendered blank'))
  await page.waitForTimeout(1000)
  await page.close()
  return problems
}

let failed = false
for (const path of paths) {
  const problems = await check(path)
  failed ||= problems.length > 0
  console.log(problems.length ? `FAIL ${path}\n  ${problems.join('\n  ')}` : `ok   ${path}`)
}
await browser.close()
process.exit(failed ? 1 : 0)
