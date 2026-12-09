import { expect, test } from '@playwright/test';
import { uniqueUsername } from './helpers';

/**
 * Keyboard-only registration journey.
 *
 * Starts from the document with Tab, then traverses tabs, inputs, language
 * controls, age consent and submit without pointer interaction. Every focus
 * stop must expose the browser's visible keyboard-focus indicator.
 */
test('registration flow is operable with keyboard only and visible focus', async ({ page }) => {
  const username = uniqueUsername('e2e_keyboard_');
  await page.goto('/auth');

  const registerTab = page.getByRole('button', { name: 'Crear cuenta' });
  const loginTab = page.getByRole('button', { name: 'Iniciar sesión' });
  const name = page.getByLabel('Nombre');
  const user = page.getByLabel('Usuario');
  const email = page.getByLabel('Correo electrónico');
  const password = page.getByLabel('Contraseña');
  const age = page.getByRole('checkbox');
  const spanish = page.getByRole('button', { name: 'Español', exact: true });
  const english = page.getByRole('button', { name: 'English', exact: true });

  await expect(name).toBeVisible();

  await page.keyboard.press('Tab');
  await expect(registerTab).toBeFocused();
  expect(await registerTab.evaluate((element) => element.matches(':focus-visible'))).toBe(true);

  await page.keyboard.press('Tab');
  await expect(loginTab).toBeFocused();
  expect(await loginTab.evaluate((element) => element.matches(':focus-visible'))).toBe(true);

  await page.keyboard.press('Tab');
  await expect(name).toBeFocused();
  expect(await name.evaluate((element) => element.matches(':focus-visible'))).toBe(true);
  await page.keyboard.insertText('Keyboard Journey');

  await page.keyboard.press('Tab');
  await expect(user).toBeFocused();
  expect(await user.evaluate((element) => element.matches(':focus-visible'))).toBe(true);
  await page.keyboard.insertText(username);

  await page.keyboard.press('Tab');
  await expect(email).toBeFocused();
  expect(await email.evaluate((element) => element.matches(':focus-visible'))).toBe(true);
  await page.keyboard.insertText(`${username}@example.com`);

  await page.keyboard.press('Tab');
  await expect(password).toBeFocused();
  expect(await password.evaluate((element) => element.matches(':focus-visible'))).toBe(true);
  await page.keyboard.insertText('e2e-test-pass-123');

  await page.keyboard.press('Tab');
  await expect(spanish).toBeFocused();
  expect(await spanish.evaluate((element) => element.matches(':focus-visible'))).toBe(true);
  await page.keyboard.press('Space');

  await page.keyboard.press('Tab');
  await expect(english).toBeFocused();
  expect(await english.evaluate((element) => element.matches(':focus-visible'))).toBe(true);
  await page.keyboard.press('Space');

  await page.keyboard.press('Tab');
  await expect(age).toBeFocused();
  expect(await age.evaluate((element) => element.matches(':focus-visible'))).toBe(true);
  await page.keyboard.press('Space');
  await expect(age).toBeChecked();

  await page.keyboard.press('Tab');
  const submit = page.getByRole('button', { name: 'Start learning' });
  await expect(submit).toBeFocused();
  expect(await submit.evaluate((element) => element.matches(':focus-visible'))).toBe(true);
  await page.keyboard.press('Enter');

  await expect(page.getByTestId('onboarding')).toBeVisible({ timeout: 15_000 });
});
