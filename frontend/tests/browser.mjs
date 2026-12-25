// Shared by the tests that drive a real browser against a running server.
import { chromium } from 'playwright-core'

const { SMOKE_EMAIL, SMOKE_PASSWORD, SMOKE_CHROME } = process.env

export async function signedInContext(base) {
  const browser = await chromium.launch(
    SMOKE_CHROME ? { executablePath: SMOKE_CHROME } : { channel: 'chrome' }
  )
  const context = await browser.newContext()
  const page = await context.newPage()
  await page.goto(`${base}/accounts/login/`)
  await page.fill('input[name=login]', SMOKE_EMAIL)
  await page.fill('input[name=password]', SMOKE_PASSWORD)
  await page.press('input[name=password]', 'Enter')
  await page.waitForURL((url) => !url.pathname.startsWith('/accounts/'))
  await page.close()
  return { browser, context }
}
