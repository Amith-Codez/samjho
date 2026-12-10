// End-to-end and accessibility checks in a real browser, with axe-core (WCAG 2.2 AA rules).
// The server runs with no AI keys, proving the whole journey works in code-only mode.
import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';

const WCAG = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

/** @param {import('@playwright/test').Page} page */
async function noViolations(page) {
  await page.evaluate(() => Promise.allSettled(document.getAnimations().map((a) => a.finished)));
  const { violations } = await new AxeBuilder({ page }).withTags(WCAG).analyze();
  expect(violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).slice(0, 3).join(' | ')}`)).toEqual([]);
}

/** @param {import('@playwright/test').Page} page */
const noSideScroll = (page) => page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth);

/** @param {import('@playwright/test').Page} page */
async function sample(page) {
  await page.goto('/');
  await page.getByRole('button', { name: 'Try a sample report' }).first().click();
  await expect(page.getByRole('heading', { name: 'Check what we read' })).toBeFocused();
  await page.getByRole('button', { name: 'Explain my report' }).click();
  await expect(page.getByRole('heading', { name: /Your report, in plain words/ })).toBeFocused();
}

test('home page has no WCAG violations', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByText('Code-only mode')).toBeVisible();
  await expect(page.getByRole('list', { name: 'Safety Guard rules' }).getByRole('listitem')).toHaveCount(10);
  await expect(page.locator('#guard-foot')).toContainText('3 of 5 sentences removed');
  await noViolations(page);
});

test('sample report: review, explain, filter, compare and questions, all accessible', async ({ page }) => {
  await sample(page);
  await expect(page.getByText('8 of 14 results are within the ranges printed on your report.')).toBeVisible();
  await expect(page.getByText('Safety Guard passed')).toBeVisible();
  await expect(page.getByRole('note')).toContainText("doesn't diagnose");
  const table = page.getByRole('region', { name: 'At a glance' }).getByRole('table');
  await expect(table.locator('tbody tr').first()).toContainText('Below range'); // outside-range first
  await expect(table.locator('tbody tr')).toHaveCount(14);
  await expect(page.locator('#cards .what').first()).toBeVisible(); // explained without a tap
  await page.getByRole('button', { name: 'Outside range (6)' }).click();
  await expect(page.locator('#cards > li:visible')).toHaveCount(6);
  await expect(page.getByRole('button', { name: 'Outside range (6)' })).toHaveAttribute('aria-pressed', 'true');
  await expect(page.getByRole('table', { name: 'Changes between the two reports' })).toContainText('went up');
  await page.getByLabel('Your own question').fill('Should I repeat this test?');
  await page.getByRole('button', { name: 'Add', exact: true }).click();
  await expect(page.getByRole('checkbox', { name: 'Should I repeat this test?' })).toBeChecked();
  await page.locator('#cards details').first().getByText('Why doctors check it').click();
  await expect(page.getByRole('link', { name: /MedlinePlus/ }).first()).toBeVisible();
  await noViolations(page);
});

test('typing values by hand: empty result is flagged and focused, then explained', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('tab', { name: 'Type values' }).click();
  await page.getByRole('button', { name: 'Start typing values' }).click();
  await page.getByLabel('Test name, row 1').fill('TSH');
  await page.getByRole('button', { name: 'Explain my report' }).click();
  await expect(page.getByRole('alert').filter({ hasText: 'needs a name and a result' })).toBeVisible();
  await expect(page.getByLabel('Result, row 1')).toBeFocused();
  await page.getByLabel('Result, row 1').fill('abc');
  await page.getByLabel('Reference range, row 1').fill('0.4 - 4.0');
  await page.getByRole('button', { name: 'Explain my report' }).click();
  await expect(page.getByRole('alert')).toHaveText('The result for TSH should be a number.');
  await expect(page.getByLabel('Result, row 1')).toHaveAttribute('aria-describedby', 'check-error');
  await page.getByLabel('Result, row 1').fill('6.2');
  await page.getByRole('button', { name: 'Explain my report' }).click();
  await expect(page.locator('#cards .status.above')).toHaveText(/Above range/);
});

test('pasted text is read by code and can be edited before explaining', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('tab', { name: 'Paste text' }).click();
  await page.getByRole('button', { name: 'Paste sample text' }).click();
  await page.getByRole('button', { name: 'Read this text' }).click();
  await expect(page.getByText('Read from your text by code. No AI saw it.')).toBeVisible();
  await expect(page.locator('#rows tr')).toHaveCount(6);
  await page.getByRole('button', { name: 'Remove row 1' }).click();
  await expect(page.locator('#rows tr')).toHaveCount(5);
  await expect(page.getByRole('button', { name: 'Remove row 5' })).toBeVisible(); // labels renumbered
});

test('lines that cannot be read are listed and can be added by hand', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('tab', { name: 'Paste text' }).click();
  await page.locator('#paste').fill('Haemoglobin 11.2 g/dL 12-15\nTSH 3.1 uIU/mL 0.4-4.0\nGlucose 96 mg/dL 70-100\nPus Cells 4-6 /hpf 0-5\nPhone 9876543210');
  await page.getByRole('button', { name: 'Read this text' }).click();
  await expect(page.getByText("We couldn't read 1 line.", { exact: false })).toBeVisible();
  await expect(page.locator('#skipped')).not.toContainText('9876543210'); // personal details dropped
  await page.getByRole('button', { name: 'Add as a test' }).click();
  await expect(page.locator('#rows tr')).toHaveCount(4);
});

test('the sample history never leaks into your own report', async ({ page }) => {
  await sample(page);
  await page.getByRole('button', { name: 'Edit values' }).click();
  await page.getByRole('button', { name: 'Back' }).click();
  await page.getByRole('tab', { name: 'Paste text' }).click();
  await page.locator('#paste').fill('Haemoglobin 10.6 g/dL 12-15\nTSH 3.1 uIU/mL 0.4-4.0\nGlucose 96 mg/dL 70-100');
  await page.getByRole('button', { name: 'Read this text' }).click();
  await page.getByRole('button', { name: 'Explain my report' }).click();
  await expect(page.locator('#compare')).toBeHidden();
});

test('Hindi: summary, labels and explanations are fixed, checked text', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Try a sample report' }).first().click();
  await page.getByLabel('Explain in').selectOption('hi');
  await page.getByRole('button', { name: 'Explain my report' }).click();
  await expect(page.locator('#summary .sentence')).toContainText('14 में से 8');
  await expect(page.getByRole('region', { name: 'एक नज़र में' })).toBeVisible();
  await noViolations(page);
});

test('arrow keys move between input tabs', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('tab', { name: 'Upload PDF or photo' }).focus();
  await page.keyboard.press('ArrowRight');
  await expect(page.getByRole('tab', { name: 'Paste text' })).toBeFocused();
  await expect(page.getByRole('tabpanel', { name: 'Paste text' })).toBeVisible();
});

test('delete everything clears the report and returns to the start', async ({ page }) => {
  await sample(page);
  await page.getByRole('button', { name: 'Delete everything now' }).click();
  await expect(page.locator('#toast')).toContainText('Everything on this page has been deleted.');
  await expect(page.getByRole('heading', { name: 'Add your report' })).toBeFocused();
  expect(await page.locator('#cards li').count()).toBe(0);
});

test('larger text and dark theme toggles stay accessible', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Larger text' }).click();
  await expect(page.locator('html')).toHaveAttribute('data-size', 'large');
  await expect(page.getByRole('button', { name: 'Larger text' })).toHaveAttribute('aria-pressed', 'true');
  await page.getByRole('button', { name: 'Dark theme' }).click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await sample(page);
  await noViolations(page);
});

test.describe('phone width', () => {
  test.use({ viewport: { width: 360, height: 780 } });
  test('no sideways scrolling and no WCAG violations', async ({ page }) => {
    await page.goto('/');
    expect(await noSideScroll(page)).toBe(true);
    await sample(page);
    expect(await noSideScroll(page)).toBe(true);
    await noViolations(page);
  });
});

test.describe('400% zoom (320 px reflow) in high-contrast mode', () => {
  test.use({ viewport: { width: 320, height: 640 }, colorScheme: 'dark', forcedColors: 'active' });
  test('reflows without sideways scrolling and stays accessible', async ({ page }) => {
    await sample(page);
    expect(await noSideScroll(page)).toBe(true);
    await noViolations(page);
  });
});
