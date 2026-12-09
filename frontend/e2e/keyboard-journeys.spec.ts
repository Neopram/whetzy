import { expect, test } from '@playwright/test';
import { uniqueUsername } from './helpers';

/**
 * Keyboard-only registration journey.
 *
 * The initial focus is placed on the first input as a deterministic start
 * point; every subsequent move, toggle and submit action uses keyboard input.
 * This intentionally covers the DOM tab order, language controls, age consent
 * and native form submission without pointer interaction.
 */
test('registration flow is operable with keyboard only', async ({ page }) => {
  const username = uniqueUsername('e2e_keyboard_');
  await page.goto('/auth');

  const name = page.getByLabel('Nombre');
  const user = page.getByLabel('Usuario');
  const email = page.getByLabel('Correo electrónico');
  const password = page.getByLabel('Contraseña');
  const age = page.getByRole('checkbox');

  await expect(name).toBeVisible();
  await name.focus();
  await expect(name).toBeFocused();
  await page.keyboard.insertText('Keyboard Journey');

  await page.keyboard.press('Tab');
  await expect(user).toBeFocused();
  await page.keyboard.insertText(username);

  await page.keyboard.press('Tab');
  await expect(email).toBeFocused();
  await page.keyboard.insertText(`${username}@example.com`);

  await page.keyboard.press('Tab');
  await expect(password).toBeFocused();
  await page.keyboard.insertText('e2e-test-pass-123');

  const spanish = page.getByRole('button', { name: 'Español', exact: true });
  const english = page.getByRole('button', { name: 'English', exact: true });
  await page.keyboard.press('Tab');
  await expect(spanish).toBeFocused();
  await page.keyboard.press('Space');

  await page.keyboard.press('Tab');
  await expect(english).toBeFocused();
  await page.keyboard.press('Space');

  await page.keyboard.press('Tab');
  await expect(age).toBeFocused();
  await page.keyboard.press('Space');
  await expect(age).toBeChecked();

  await page.keyboard.press('Tab');
  const submit = page.getByRole('button', { name: 'START LEARNING' });
  await expect(submit).toBeFocused();
  await page.keyboard.press('Enter');

  await expect(page.getByTestId('onboarding')).toBeVisible({ timeout: 15_000 });
});
