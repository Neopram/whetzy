import { test, expect } from '@playwright/test';
import {
  answerCurrentQuestion,
  markLessonSeen,
  registerUser,
  uniqueUsername,
} from './helpers';

type JsonObject = Record<string, any>;

test('lesson → ten-question practice → server progress is persisted end to end', async ({ page }) => {
  test.setTimeout(120_000);
  const username = uniqueUsername('e2e_learning_journey_');
  await registerUser(page, { username, displayName: 'E2E Learning Journey' });
  await markLessonSeen(page, 'sk010101');

  const beforeDashboardResponse = await page.request.get('/api/v1/progress/dashboard');
  expect(beforeDashboardResponse.ok()).toBe(true);
  const beforeDashboard = await beforeDashboardResponse.json() as JsonObject;

  const beforeSkillsResponse = await page.request.get('/api/v1/progress/skills');
  expect(beforeSkillsResponse.ok()).toBe(true);
  const beforeSkills = await beforeSkillsResponse.json() as JsonObject[];
  const practiceAttemptsBefore = beforeSkills.reduce(
    (total, skill) => total + Number(skill.practice_attempts ?? 0),
    0,
  );

  const observed = {
    start: [] as { request: JsonObject; response: JsonObject }[],
    answers: [] as { request: JsonObject; response: JsonObject }[],
    end: [] as { request: JsonObject; response: JsonObject }[],
  };
  const pending: Promise<void>[] = [];

  page.on('response', (response) => {
    const request = response.request();
    if (request.method() !== 'POST') return;
    const pathname = new URL(response.url()).pathname;
    const bucket = pathname === '/api/v1/quiz/start'
      ? observed.start
      : pathname === '/api/v1/quiz/answer'
        ? observed.answers
        : pathname === '/api/v1/quiz/end'
          ? observed.end
          : null;
    if (!bucket) return;

    pending.push((async () => {
      const requestBody = (request.postDataJSON() ?? {}) as JsonObject;
      const responseBody = response.ok()
        ? await response.json() as JsonObject
        : { __status: response.status() };
      bucket.push({ request: requestBody, response: responseBody });
    })());
  });

  await page.getByRole('button', { name: 'ESTUDIAR AHORA' }).click();
  await expect(page.locator('[class*="questionCard_"]')).toBeVisible({ timeout: 15_000 });

  for (let index = 0; index < 10; index++) {
    await answerCurrentQuestion(page);
    await page.getByRole('button', { name: /^(SIGUIENTE|VER RESULTADOS)$/ }).click();
  }

  await expect(page.locator('[class*="summaryGrade_"]')).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText(/% de precisión/i)).toBeVisible();
  await page.getByRole('button', { name: 'CONTINUAR' }).click();
  await expect(page.getByRole('button', { name: 'Hoy', exact: true })).toBeVisible();

  await Promise.all(pending);

  expect(observed.start).toHaveLength(1);
  expect(observed.end).toHaveLength(1);
  expect(observed.answers).toHaveLength(10);

  const sessionId = observed.start[0].response.session_id as string;
  expect(sessionId).toBeTruthy();
  expect(observed.start[0].response.question?.id).toBeTruthy();

  for (const answer of observed.answers) {
    expect(answer.request.session_id).toBe(sessionId);
    expect(answer.response.__status).toBeUndefined();
    expect(typeof answer.response.correct).toBe('boolean');
    expect(answer.response.skill_mastery).toBeTruthy();
  }
  expect(observed.end[0].request.session_id).toBe(sessionId);

  const end = observed.end[0].response;
  expect(end.__status).toBeUndefined();
  expect(end.total_questions).toBe(10);
  expect(end.correct).toBe(
    observed.answers.filter((answer) => answer.response.correct === true).length,
  );

  const afterDashboardResponse = await page.request.get('/api/v1/progress/dashboard');
  expect(afterDashboardResponse.ok()).toBe(true);
  const afterDashboard = await afterDashboardResponse.json() as JsonObject;
  expect(afterDashboard.total_sessions).toBe(Number(beforeDashboard.total_sessions) + 1);
  expect(afterDashboard.total_questions_answered).toBe(
    Number(beforeDashboard.total_questions_answered) + 10,
  );

  const afterSkillsResponse = await page.request.get('/api/v1/progress/skills');
  expect(afterSkillsResponse.ok()).toBe(true);
  const afterSkills = await afterSkillsResponse.json() as JsonObject[];
  const practiceAttemptsAfter = afterSkills.reduce(
    (total, skill) => total + Number(skill.practice_attempts ?? 0),
    0,
  );
  expect(practiceAttemptsAfter).toBe(practiceAttemptsBefore + 10);
});
