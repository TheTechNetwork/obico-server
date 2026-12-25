// Links a simulated printer and prints on it, in a real browser against a running server.
// The printer is OctoPrint with its built-in virtual printer and the Obico plugin; its
// webcam must point at port 4020 here, where this script plays the camera.
// usage: SMOKE_EMAIL=... SMOKE_PASSWORD=... OCTOPRINT_KEY=... \
//   node tests/printer.mjs http://localhost:3334 http://localhost:5000
import assert from 'node:assert/strict'
import { createServer } from 'node:http'
import { signedInContext } from './browser.mjs'

const [base, octoprint] = process.argv.slice(2)
const { browser, context } = await signedInContext(base)
context.setDefaultTimeout(20000)
const page = await context.newPage()
const camera = await startCamera()
let control // the address of the printer's control page

async function startCamera() {
  const scene = await context.newPage()
  const pictures = []
  for (const color of ['teal', 'navy']) {
    await scene.setContent(`<body style="background: ${color}; color: white"><h1>Simulated camera</h1>`)
    pictures.push(await scene.screenshot({ type: 'jpeg' }))
  }
  await scene.close()
  return createServer((request, response) => {
    if (request.url !== '/stream') {
      response.setHeader('content-type', 'image/jpeg')
      response.end(pictures[0])
      return
    }
    response.setHeader('content-type', 'multipart/x-mixed-replace; boundary=frame')
    let count = 0
    const timer = setInterval(() => {
      const picture = pictures[Math.floor(count++ / 25) % 2] // changes color once a second
      response.write(`--frame\r\nContent-Type: image/jpeg\r\nContent-Length: ${picture.length}\r\n\r\n`)
      response.write(picture)
      response.write('\r\n')
    }, 40) // 25 a second, the rate ffmpeg assumes
    response.on('close', () => clearInterval(timer))
  }).listen(4020)
}

async function askOctoPrint(path, body) {
  const response = await fetch(`${octoprint}/api/${path}`, {
    method: body ? 'POST' : 'GET',
    headers: { 'X-Api-Key': process.env.OCTOPRINT_KEY, 'content-type': 'application/json' },
    body: body && JSON.stringify(body),
  })
  assert.ok(response.ok, `OctoPrint answered ${response.status} to ${path}`)
  return response.json()
}

async function link() {
  await page.goto(`${base}/printers/wizard/link/octoprint/`)
  await page.getByRole('button', { name: 'Switch to Manual Linking' }).click()
  await page.getByText('6-digit verification code').click()
  const code = page.locator('input.code-btn[disabled]')
  await page.waitForFunction((el) => /^\d{6}$/.test(el.value), await code.elementHandle())
  const { succeeded } = await askOctoPrint('plugin/obico', {
    command: 'verify_code',
    code: await code.inputValue(),
    endpoint_prefix: base,
  })
  assert.ok(succeeded, 'the plugin could not link with the code from the page')
  await page.waitForURL(/\/printers\/wizard\/success\/\d+/)
  control = `${base}/printers/${page.url().match(/success\/(\d+)/)[1]}/control/`
}

async function showStatusAndCamera() {
  await page.goto(control)
  await page.getByText('Open G-Code File to Start Printing').waitFor()
  await page.locator('.temp-item .value').first().waitFor()
  await page.waitForFunction(() =>
    [...document.querySelectorAll('.stream-container img.stackedImage')].some(
      (img) => img.src.includes('/media/') && img.naturalWidth > 0
    )
  )
}

async function watchLiveVideo() {
  await page.goto(control)
  // Two seconds of video that keeps playing, not just a first frame.
  await page.waitForFunction(() => {
    const video = [...document.querySelectorAll('.stream-container video')].find((v) => v.checkVisibility())
    return video?.videoWidth > 0 && video.currentTime > 2 && video.getVideoPlaybackQuality().totalVideoFrames > 10
  })
}

async function setTemperature() {
  await page.locator('.temp-item').first().click()
  await page.locator('#id_preset').selectOption({ index: 1 })
  const target = await page.locator('#target-temp').inputValue()
  await page.locator('.swal2-confirm').click()
  await page.locator('.temp-item .target', { hasText: target }).first().waitFor()
}

async function useTerminal() {
  await page.goto(control.replace('control', 'terminal'))
  await page.getByText('Terminal feed is off').waitFor()
  await page.locator('button:has(.fa-power-off)').click()
  await page.getByText('Terminal feed is off').waitFor({ state: 'detached' })
  const input = page.getByPlaceholder('Enter code...')
  await input.fill('M115')
  await input.press('Enter')
  await page.getByText(/FIRMWARE_NAME/).first().waitFor()
}

async function print() {
  const gcode = ['G28', 'M109 S50', ...Array(400).fill('G4 P250'), 'M104 S0'].join('\n')
  await page.goto(`${base}/g_code_folders/cloud/`)
  await page.locator('input.dz-hidden-input').setInputFiles({
    name: 'simulated.gcode', mimeType: 'text/plain', buffer: Buffer.from(gcode),
  })
  await page.locator('.item', { hasText: 'simulated.gcode' }).first().click()
  await page.locator('.printer-item', { hasText: 'Ready' }).first().click()
  await page.getByRole('button', { name: /^Print on/ }).click()
  await page.getByRole('button', { name: 'Print!' }).click()
  await page.getByRole('button', { name: 'Redirect now' }).click()
  await page.waitForURL(control)

  await page.getByText('Printer is Currently Printing').waitFor()
  await page.getByRole('button', { name: 'Pause' }).click()
  await confirm()
  await page.getByText('Print is Paused').waitFor()
  assert.equal((await askOctoPrint('job')).state, 'Paused')
  await page.getByRole('button', { name: 'Resume' }).click()
  await page.getByText('Printer is Currently Printing').waitFor()
  await page.getByRole('button', { name: 'Cancel', exact: true }).click()
  await confirm()
  await page.getByText('Open G-Code File to Start Printing').waitFor()

  await page.goto(`${base}/print_history/`)
  await page.getByText('simulated.gcode').first().waitFor()
}

async function confirm() {
  await page.locator('.swal2-confirm').click()
}

async function openOctoPrintThroughTheServer() {
  await page.goto(control.replace('/printers/', '/tunnels/').replace('control/', ''))
  await page.getByRole('button', { name: 'OK' }).click()
  await page.waitForURL((url) => url.port !== new URL(base).port)
  await page.locator('#login-user').fill('smoke')
  await page.locator('#login-password').fill('smoke')
  await page.locator('#login-button').click()
  // OctoPrint shows its state only once its websocket works through the tunnel.
  await page.locator('#state').getByText('Operational').waitFor()
}

let failed = false
// Each step needs the ones before it, so stop at the first failure.
for (const step of [
  link,
  showStatusAndCamera,
  setTemperature,
  useTerminal,
  print,
  openOctoPrintThroughTheServer,
  watchLiveVideo,
]) {
  try {
    await step()
    console.log(`ok   ${step.name}`)
  } catch (error) {
    failed = true
    console.log(`FAIL ${step.name}\n${error.stack}`)
    break
  }
}
await browser.close()
camera.close()
camera.closeAllConnections()
process.exit(failed ? 1 : 0)
