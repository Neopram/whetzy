import { test, expect } from '@playwright/test';
import { registerUser, uniqueUsername } from './helpers';

type JsonObject = Record<string, any>;

async function openPlacement(page: import('@playwright/test').Page) {
  await page.getByRole('button', { name: 'Rutas' }).click();
  await page.getByRole('button', { name: /¿Ya sabes algo de esto\?/ }).click();
  await page.getByRole('button', { name: 'COMENZAR EXAMEN' }).click();
}

async function answerPlacementUntilResult(page: import('@playwright/test').Page) {
  const result = page.getByRole('heading', { name: /Tu nivel estimado/ });
  const option = page.getByTestId('placement-option').first();
  const deadline = Date.now() + 150_000;
  while (Date.now() < deadline) {
    if (await result.isVisible()) return;
    if (await option.isVisible().catch(() => false) && await option.isEnabled().catch(() => false)) {
      await option.click().catch(() => undefined);
    }
    await page.waitForTimeout(200);
  }
  await expect(result).toBeVisible();
}

test.describe('delivery snapshot journeys', () => {
  test('placement accepts only the 20 questions delivered in sequence', async ({ page }) => {
    test.setTimeout(200_000);
    const resultResponse = page.waitForResponse((response) => {
      const pathname = new URL(response.url()).pathname;
      return response.request().method() === 'GET'
        && pathname.startsWith('/api/v1/placement/')
        && pathname.endsWith('/result');
    }, { timeout: 170_000 });

    await registerUser(page, {
      username: uniqueUsername('e2e_place_snapshot_'),
      displayName: 'E2E Placement Snapshot',
    });

    const observed = {
      start: [] as JsonObject[],
      answers: [] as { request: JsonObject; response: JsonObject; status: number }[],
    };
    const pending: Promise<void>[] = [];

    page.on('response', (response) => {
      const request = response.request();
      const pathname = new URL(response.url()).pathname;
      if (request.method() === 'POST' && pathname === '/api/v1/placement/start') {
        pending.push((async () => {
          observed.start.push(response.ok()
            ? await response.json() as JsonObject
            : { __status: response.status() });
        })());
      }
      if (request.method() === 'POST' && pathname === '/api/v1/placement/answer') {
        pending.push((async () => {
          observed.answers.push({
            request: (request.postDataJSON() ?? {}) as JsonObject,
            response: response.ok()
              ? await response.json() as JsonObject
              : { __status: response.status() },
            status: response.status(),
          });
        })());
      }
    });

    await openPlacement(page);
    await expect(page.getByText('Pregunta 1 de 20')).toBeVisible();
    await answerPlacementUntilResult(page);
    await expect(page.getByRole('heading', { name: /Tu nivel estimado/ })).toBeVisible();

    const placementResult = await (await resultResponse).json() as JsonObject;
    await Promise.all(pending);
    expect(observed.start).toHaveLength(1);
    expect(observed.answers).toHaveLength(20);

    const sessionId = observed.start[0].session_id as string;
    const firstQuestionId = observed.start[0].question?.id as string;
    expect(sessionId).toBeTruthy();
    expect(firstQuestionId).toBeTruthy();

    const deliveredIds = [firstQuestionId];
    for (let index = 0; index < observed.answers.length; index++) {
      const item = observed.answers[index];
      expect(item.status).toBe(200);
      expect(item.request.session_id).toBe(sessionId);
      expect(item.request.question_id).toBe(deliveredIds[index]);
      expect(item.response.__status).toBeUndefined();

      const next = item.response.next_question?.id as string | undefined;
      if (next) deliveredIds.push(next);
      if (index < observed.answers.length - 1) {
        expect(item.response.finished).toBe(false);
        expect(next).toBeTruthy();
      } else {
        expect(item.response.finished).toBe(true);
        expect(next).toBeUndefined();
      }
    }

    expect(deliveredIds).toHaveLength(20);
    expect(new Set(deliveredIds).size).toBe(20);
    expect(placementResult.session_id).toBe(sessionId);
    expect(placementResult.total_questions).toBe(20);
    expect(placementResult.snapshot_status).toBe('frozen_v1');
    expect(placementResult.evidence_eligible).toBe(true);
    await expect(page.getByRole('button', { name: 'IR A HOY' })).toBeVisible();
  });

  test('mock exam submits only ids from its frozen 65-question delivery', async ({ page }) => {
    test.setTimeout(120_000);
    await registerUser(page, {
      username: uniqueUsername('e2e_mock_snapshot_'),
      displayName: 'E2E Mock Snapshot',
    });

    const observed = {
      start: [] as JsonObject[],
      submit: [] as { request: JsonObject; response: JsonObject; status: number }[],
    };
    const pending: Promise<void>[] = [];

    page.on('response', (response) => {
      const request = response.request();
      const pathname = new URL(response.url()).pathname;
      if (request.method() !== 'POST') return;
      if (pathname === '/api/v1/exams/mock/start') {
        pending.push((async () => {
          observed.start.push(response.ok()
            ? await response.json() as JsonObject
            : { __status: response.status() });
        })());
      }
      if (/^\/api\/v1\/exams\/mock\/[^/]+\/submit$/.test(pathname)) {
        pending.push((async () => {
          observed.submit.push({
            request: (request.postDataJSON() ?? {}) as JsonObject,
            response: response.ok()
              ? await response.json() as JsonObject
              : { __status: response.status() },
            status: response.status(),
          });
        })());
      }
    });

    await page.getByRole('button', { name: 'Rutas' }).click();
    await page.getByRole('button', { name: /Todas las rutas/ }).click();
    await page.getByRole('button', { name: /AWS Certified Cloud Practitioner/ }).click();
    const cta = page.getByRole('button', { name: /Simulacro de examen|Mock exam/ });
    await expect(cta).toBeVisible({ timeout: 15_000 });
    await cta.click();
    await expect(page.getByText(/65/)).toBeVisible();
    await page.getByRole('button', { name: /EMPEZAR SIMULACRO|START MOCK EXAM/ }).click();

    await expect(page.getByRole('radiogroup')).toBeVisible({ timeout: 30_000 });
    await expect(page.getByRole('timer')).toBeVisible();
    await expect(page.getByText(/de 65|of 65/)).toBeVisible();

    for (let index = 0; index < 3; index++) {
      await page.getByRole('radio').first().click();
      await page.getByRole('button', { name: /^(Siguiente|Next)$/ }).click();
    }
    for (let index = 3; index < 64; index++) {
      await page.getByRole('button', { name: /^(Siguiente|Next)$/ }).click();
    }
    await page.getByRole('button', { name: /^(ENTREGAR|SUBMIT)$/ }).click();
    await page.getByRole('alertdialog')
      .getByRole('button', { name: /Entregar igualmente|Submit anyway/ }).click();
    await expect(page.getByText(/Resultado del simulacro|Mock exam result/)).toBeVisible({
      timeout: 30_000,
    });

    await Promise.all(pending);
    expect(observed.start).toHaveLength(1);
    expect(observed.submit).toHaveLength(1);

    const started = observed.start[0];
    const submitted = observed.submit[0];
    expect(started.__status).toBeUndefined();
    expect(submitted.status).toBe(200);
    const attemptId = started.attempt_id as string;
    const deliveredIds = (started.questions as JsonObject[]).map((question) => question.id as string);
    expect(deliveredIds).toHaveLength(65);
    expect(new Set(deliveredIds).size).toBe(65);

    const submittedAnswers = submitted.request.answers as JsonObject[];
    expect(submittedAnswers).toHaveLength(3);
    for (const answer of submittedAnswers) {
      expect(deliveredIds).toContain(answer.question_id);
    }
    expect(new Set(submittedAnswers.map((answer) => answer.question_id)).size).toBe(3);

    const result = submitted.response.report as JsonObject;
    expect(submitted.response.attempt_id).toBe(attemptId);
    expect(result.questions).toBe(65);
    expect(result.answered).toBe(3);
    expect(result.unanswered).toBe(62);
    expect(result.snapshot_status).toBe('frozen_v1');
    expect(result.evidence_eligible).toBe(true);
  });
});
