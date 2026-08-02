import { expect, test } from '@playwright/test'

test.describe('CloudPilot UI', () => {
  test('login page renders brand and form', async ({ page }) => {
    await page.goto('/login')
    await expect(page.getByText('CloudPilot AI')).toBeVisible()
    await expect(page.getByRole('button', { name: 'Sign in' })).toBeVisible()
    await expect(page.getByLabel('Email')).toBeVisible()
    await expect(page.getByLabel('Password')).toBeVisible()
  })

  test('unauthenticated root redirects to login', async ({ page }) => {
    await page.goto('/')
    await expect(page).toHaveURL(/\/login/)
  })

  test('theme toggle is interactive on login', async ({ page }) => {
    await page.goto('/login')
    const toggle = page.getByRole('button', { name: /Dark mode|Light mode/ })
    await expect(toggle).toBeVisible()
    await toggle.click()
    await expect(page.getByRole('button', { name: /Dark mode|Light mode/ })).toBeVisible()
  })
})
