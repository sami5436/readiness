import { expect, test } from '@playwright/test'

// Work orders from the committed squadron data.
const LAST_VALVE = { tail: 'RD-133', order: 752 }

let pageErrors: Error[]

test.beforeEach(async ({ page, request }) => {
  await request.post('/api/demo/reset')
  pageErrors = []
  page.on('pageerror', (error) => pageErrors.push(error))
})

test.afterEach(() => {
  expect(pageErrors).toEqual([])
})

test('every page opens without an error', async ({ page }) => {
  const headings = {
    '/': 'aircraft are mission capable',
    '/aircraft/RD-119': 'RD-119',
    '/downtime': 'hours on the ground',
    '/ask': 'Ask the records',
    '/gaps': 'What the records cannot tell you',
    '/nowhere': 'There is no page here',
  }
  for (const [path, heading] of Object.entries(headings)) {
    await page.goto(path)
    await expect(page.getByRole('heading', { level: 1 })).toContainText(heading)
  }
})

test('clicking between pages works', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: 'Downtime' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toContainText('hours on the ground')
  await page.getByRole('link', { name: 'RD-133' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('RD-133')
  await page.getByRole('link', { name: 'Status board' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toContainText('mission capable')
})

test('fixing an aircraft puts it back in service', async ({ page }) => {
  await page.goto('/')
  const headline = page.getByRole('heading', { level: 1 })
  const row = page.getByRole('article').filter({ hasText: 'RD-126' })
  await expect(headline).toContainText('26 of 40')

  await row.getByRole('button', { name: 'Issue part' }).click()
  await page.getByRole('button', { name: 'Issue 1 part' }).dblclick()
  await expect(row).toContainText('ready to install')
  await expect(headline).toContainText('26 of 40') // a part on the bench fixes nothing yet

  await row.getByRole('button', { name: 'Finish repair' }).click()
  await expect(headline).toContainText('27 of 40')
  await expect(row).toHaveCount(0)
})

test('the dialog explains when someone else took the last part', async ({ page, request }) => {
  await page.goto('/')
  const row = page.getByRole('article').filter({ hasText: LAST_VALVE.tail })
  await row.getByRole('button', { name: 'Issue part' }).click()
  const submit = page.getByRole('button', { name: 'Issue 1 part' })
  await expect(submit).toBeVisible()

  const url = `/api/work-orders/${LAST_VALVE.order}`
  const [bin] = await (await request.get(`${url}/stock`)).json()
  await request.post(`${url}/parts`, {
    data: { request_id: crypto.randomUUID(), bin: bin.bin, quantity: 1 },
  })
  await submit.click()
  await expect(page.getByRole('alert')).toHaveText(/Someone already issued/)
})

test('no page scrolls sideways on a phone', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  for (const path of ['/', '/aircraft/RD-119', '/downtime', '/ask', '/gaps']) {
    await page.goto(path)
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    const extra = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)
    expect(extra, path).toBeLessThanOrEqual(0)
  }
})
