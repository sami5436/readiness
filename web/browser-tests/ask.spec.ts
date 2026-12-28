import { expect, test } from '@playwright/test'

// The model is replaced here, so these tests are free and give the same result every time.
const ANSWER = {
  question: '',
  note: 'Adds up the hours each part kept an aircraft from flying.',
  sql: 'SELECT part_name, sum(hours_down) AS hours_lost FROM ask.repair GROUP BY part_name',
  columns: ['part_name', 'hours_lost', 'last_failed_on', 'tail'],
  rows: [
    ['HYDRAULIC PUMP', 2717.1, '2026-01-09', 'RD-126'],
    ['BRAKE ASSEMBLY', 1200, null, 'RD-102'],
  ],
  truncated: false,
}

test('an answer shows a table, and the query behind it', async ({ page }) => {
  await page.route('**/api/questions', (route) => route.fulfill({ json: ANSWER }))
  await page.goto('/ask')
  await page.getByLabel('Your question').fill('What costs the most hours?')
  await page.getByRole('button', { name: 'Ask', exact: true }).click()

  const row = page.getByRole('row').filter({ hasText: 'HYDRAULIC PUMP' })
  await expect(row).toContainText('2,717.1')
  await expect(row).toContainText('9 Jan 2026')
  await expect(row.getByRole('link', { name: 'RD-126' })).toHaveAttribute('href', '/aircraft/RD-126')
  await expect(page.getByRole('row').filter({ hasText: 'BRAKE' })).toContainText('1,200.0')
  await expect(page.getByRole('columnheader', { name: 'Hours lost' })).toBeVisible()

  await expect(page.locator('pre')).toBeHidden()
  await page.getByText('Show the query').click()
  await expect(page.locator('pre')).toHaveText(ANSWER.sql)

  await page.goBack()
  await expect(page.getByText('Try one of these')).toBeVisible()
  await expect(page.getByLabel('Your question')).toHaveValue('')
})

test('a question outside the records gets a reason, not a number', async ({ page }) => {
  const declined = { ...ANSWER, sql: null, note: 'They do not name mechanics.', columns: [], rows: [] }
  await page.route('**/api/questions', (route) => route.fulfill({ json: declined }))
  await page.goto('/ask')
  await page.getByRole('button', { name: 'Which mechanic closes repairs the fastest?' }).click()
  await expect(page.getByText('The records cannot answer this. They do not name mechanics.')).toBeVisible()
  await expect(page.getByRole('table')).toHaveCount(0)
})

test('a used up free limit is explained and asked only once', async ({ page }) => {
  let requests = 0
  await page.route('**/api/questions', (route) => {
    requests += 1
    return route.fulfill({ status: 503, json: { detail: 'The free question limit is used up.' } })
  })
  await page.goto('/ask?q=How many aircraft are grounded?')
  await expect(page.getByRole('alert')).toContainText('The free question limit is used up.')
  expect(requests).toBe(1)
})
