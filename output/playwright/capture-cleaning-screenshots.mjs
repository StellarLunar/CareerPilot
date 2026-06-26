import { mkdir, writeFile } from 'node:fs/promises'
import { resolve } from 'node:path'

const chromePort = process.env.CHROME_DEBUG_PORT ?? '19753'
const targetUrl = process.env.TARGET_URL ?? 'http://127.0.0.1:5173/cleaning'
const outDir = resolve('output/playwright')

class CdpClient {
  constructor(url) {
    this.url = url
    this.nextId = 1
    this.pending = new Map()
  }

  async connect() {
    this.ws = new WebSocket(this.url)
    this.ws.addEventListener('message', (event) => {
      const payload = JSON.parse(event.data)
      if (!payload.id) return
      const waiter = this.pending.get(payload.id)
      if (!waiter) return
      this.pending.delete(payload.id)
      if (payload.error) {
        waiter.reject(new Error(payload.error.message))
      } else {
        waiter.resolve(payload.result ?? {})
      }
    })
    await new Promise((resolveOpen, rejectOpen) => {
      this.ws.addEventListener('open', resolveOpen, { once: true })
      this.ws.addEventListener('error', rejectOpen, { once: true })
    })
  }

  send(method, params = {}) {
    const id = this.nextId++
    this.ws.send(JSON.stringify({ id, method, params }))
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject })
      setTimeout(() => {
        if (this.pending.has(id)) {
          this.pending.delete(id)
          reject(new Error(`${method} 超时`))
        }
      }, 15000)
    })
  }

  close() {
    this.ws?.close()
  }
}

async function openTarget() {
  const response = await fetch(`http://127.0.0.1:${chromePort}/json/new?${encodeURIComponent(targetUrl)}`, {
    method: 'PUT',
  })
  if (!response.ok) {
    throw new Error(`创建页面失败：${response.status}`)
  }
  return response.json()
}

async function capture(width, height, label) {
  const page = await openTarget()
  const cdp = new CdpClient(page.webSocketDebuggerUrl)
  await cdp.connect()
  try {
    await cdp.send('Page.enable')
    await cdp.send('Runtime.enable')
    await cdp.send('Emulation.setDeviceMetricsOverride', {
      width,
      height,
      deviceScaleFactor: 1,
      mobile: width < 900,
    })
    await cdp.send('Page.navigate', { url: targetUrl })
    await new Promise((resolveWait) => setTimeout(resolveWait, 3500))
    const textResult = await cdp.send('Runtime.evaluate', {
      expression: `document.body.innerText`,
      returnByValue: true,
    })
    const bodyText = textResult.result?.value ?? ''
    const screenshot = await cdp.send('Page.captureScreenshot', {
      format: 'png',
      captureBeyondViewport: true,
      fromSurface: true,
    })
    const file = resolve(outDir, `cleaning-center-${label}.png`)
    await writeFile(file, Buffer.from(screenshot.data, 'base64'))
    console.log(`${label}: hasTitle=${bodyText.includes('清洗中心')} hasHero=${bodyText.includes('岗位数据治理')} file=${file}`)
  } finally {
    cdp.close()
  }
}

await mkdir(outDir, { recursive: true })
await capture(1920, 1080, '1920')
await capture(1440, 900, '1440')
await capture(768, 900, '768')
