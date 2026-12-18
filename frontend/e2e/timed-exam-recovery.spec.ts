import { test, expect } from '@playwright/test';
import { registerUser, uniqueUsername } from './helpers';

/**
 * QA-16-005 — same authenticated learner resumes the same timed sitting after
 * a full page reload. This is intentionally a real backend/browser contract:
 * request interception would not prove database persistence or ownership.
 *
 * The spec is authored only. It must not be executed until final acceptance.
 */

test.describe('timed exam recovery', () => {
  test('certification mock restores attempt id, deadline, current question and selected answers', async ({ page }) => {
    await registerUser(page, {
      username: uniqueUsername('e2e_resume_mock_'),
      displayName: 'E2E Resume Mock',
    });

    await page.getByRole('button', { name: 'Rutas' }).click();
    await page.getByRole('button', { name: /Todas las rutas/ }).click();
    await page.getByRole('button', { name: /AWS Certified Cloud Practitioner/ }).click();
    await page.getByRole('button', { name: /Simulacro de examen|Mock exam/ }).click();

    const startResponsePromise = page.waitForResponse((response) =>
      response.url().includes('/exams/mock/start') && response.request().method() === 'POST',
    );
    await page.getByRole('button', { name: /EMPEZAR SIMULACRO|START MOCK EXAM/ }).click();
    const started = await (await startResponsePromise).json();
    await expect(page.getByRole('radiogroup')).toBeVisible({ timeout: 30_000 });

    const firstSavePromise = page.waitForResponse((response) =>
      response.url().includes(`/exams/attempts/${started.attempt_id}/progress`)
      && response.request().method() === 'PUT',
    );
    await page.getByRole('radio').nth(1).click();
    expect((await firstSavePromise).status()).toBe(200);

    const secondSavePromise = page.waitForResponse((response) =>
      response.url().includes(`/exams/attempts/${started.attempt_id}/progress`)
      && response.request().method() === 'PUT',
    );
    await page.getByRole('button', { name: /^(Siguiente|Next)$/ }).click();
    expect((await secondSavePromise).status()).toBe(200);

    await page.reload();
    await page.getByRole('button', { name: 'Rutas' }).click();
    await page.getByRole('button', { name: /Todas las rutas/ }).click();
    await page.getByRole('button', { name: /AWS Certified Cloud Practitioner/ }).click();

    const resumeResponsePromise = page.waitForResponse((response) =>
      response.url().includes('/exams/mock/active')
      && response.request().method() === 'GET',
    );
    await page.getByRole('button', { name: /Simulacro de examen|Mock exam/ }).click();
    const resumed = await (await resumeResponsePromise).json();

    expect(resumed.attempt_id).toBe(started.attempt_id);
    expect(resumed.expires_at).toBe(started.expires_at);
    expect(resumed.questions.map((question: { id: string }) => question.id))
      .toEqual(started.questions.map((question: { id: string }) => question.id));
    expect(resumed.current_index).toBe(1);
    expect(resumed.saved_answers[started.questions[0].id]).toBe(1);

    await expect(page.getByRole('radiogroup')).toBeVisible({ timeout: 30_000 });
    await expect(page.getByText(/Pregunta 2 de 65|Question 2 of 65/)).toBeVisible();
    await page.getByRole('button', { name: /^(Anterior|Previous)$/ }).click();
    await expect(page.getByRole('radio').nth(1)).toBeChecked();
  });

  test('track final restores the same attempt and saved answer after reload', async ({ page }) => {
    await registerUser(page, {
      username: uniqueUsername('e2e_resume_track_'),
      displayName: 'E2E Resume Track',
    });

    await page.getByRole('button', { name: 'Rutas' }).click();
    const finalCta = page.getByRole('button', { name: /Examen final del curso|Course final exam/ });
    await expect(finalCta).toBeVisible({ timeout: 15_000 });
    await finalCta.click();

    const startResponsePromise = page.waitForResponse((response) =>
      response.url().includes('/exams/track/') && response.url().endsWith('/start')
      && response.request().method() === 'POST',
    );
    await page.getByRole('button', { name: /EMPEZAR EXAMEN|START EXAM/ }).click();
    const started = await (await startResponsePromise).json();
    await expect(page.getByRole('radiogroup')).toBeVisible({ timeout: 30_000 });

    const firstSavePromise = page.waitForResponse((response) =>
      response.url().includes(`/exams/attempts/${started.attempt_id}/progress`)
      && response.request().method() === 'PUT',
    );
    await page.getByRole('radio').nth(1).click();
    expect((await firstSavePromise).status()).toBe(200);
    const secondSavePromise = page.waitForResponse((response) =>
      response.url().includes(`/exams/attempts/${started.attempt_id}/progress`)
      && response.request().method() === 'PUT',
    );
    await page.getByRole('button', { name: /^(Siguiente|Next)$/ }).click();
    expect((await secondSavePromise).status()).toBe(200);

    await page.reload();
    await page.getByRole('button', { name: 'Rutas' }).click();
    const reopenedFinalCta = page.getByRole('button', { name: /Examen final del curso|Course final exam/ });
    await expect(reopenedFinalCta).toBeVisible({ timeout: 15_000 });
    const resumeResponsePromise = page.waitForResponse((response) =>
      response.url().includes('/exams/track/active')
      && response.request().method() === 'GET',
    );
    await reopenedFinalCta.click();
    const resumed = await (await resumeResponsePromise).json();
    expect(resumed.attempt_id).toBe(started.attempt_id);
    expect(resumed.expires_at).toBe(started.expires_at);
    expect(resumed.current_index).toBe(1);
    expect(resumed.saved_answers[started.questions[0].id]).toBe(1);
    expect(resumed.questions.map((question: { id: string }) => question.id))
      .toEqual(started.questions.map((question: { id: string }) => question.id));

    await expect(page.getByRole('radiogroup')).toBeVisible({ timeout: 30_000 });
    await expect(page.getByText(/Pregunta 2 de|Question 2 of/)).toBeVisible();
    await page.getByRole('button', { name: /^(Anterior|Previous)$/ }).click();
    await expect(page.getByRole('radio').nth(1)).toBeChecked();
  });
});
