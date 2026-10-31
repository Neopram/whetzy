/**
 * 53.4 (ADR-82 #2, ADR-86): el onboarding en patrón A. Fija lo que esta oleada
 * decide y no vigila `onboarding.alta` (el recorrido y lo que va al servidor):
 * - cada paso es una QuestionCard: un segmento por paso, y el de la
 *   certificación entra creciendo cuando aparece;
 * - volver no pierde lo elegido: la baldosa de antes sale pulsada;
 * - volver y cambiar de ruta u objetivo suelta la certificación que ya no vale
 *   (antes no había vuelta atrás y no podía pasar);
 * - las teclas 1–9 eligen en los pasos de baldosas sueltas.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import i18n from '../i18n';
import OnboardingScreen from '../pages/OnboardingScreen';
import { useAppStore } from '../stores/useAppStore';
import { auth, content, type TrackRead } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    auth: { ...actual.auth, updateMe: vi.fn() },
    content: { ...actual.content, tracks: vi.fn() },
  };
});

const updateMe = auth.updateMe as unknown as ReturnType<typeof vi.fn>;
const tracks = content.tracks as unknown as ReturnType<typeof vi.fn>;

function tr(id: string, name: string, cert = false): TrackRead {
  return {
    id, name_es: name, name_en: name, order: 0, icon: '·', color: '#000', total_questions: 1,
    is_certification: cert, cert_provider: null, exam_question_count: null, exam_duration_minutes: null,
  };
}

beforeEach(async () => {
  vi.clearAllMocks();
  localStorage.clear();
  await i18n.changeLanguage('es');
  updateMe.mockResolvedValue({});
  tracks.mockResolvedValue([
    tr('track01', 'Python Básico'),
    tr('track04', 'Ingeniería de Software'),
    tr('track09', 'PCEP', true),
  ]);
  useAppStore.setState({ startPlacement: vi.fn(), setScreen: vi.fn() });
});
afterEach(cleanup);

const click = async (name: string | RegExp) => fireEvent.click(await screen.findByRole('button', { name }));
const segs = () => Array.from(document.querySelectorAll('[data-s]')).map((s) => s.getAttribute('data-s'));

describe('53.4: onboarding en patrón A', () => {
  it('un segmento por paso; el de la certificación aparece y entra creciendo', async () => {
    render(<OnboardingScreen onDone={() => {}} />);
    expect(screen.getByText('Paso 1 de 4')).toBeTruthy();
    expect(segs()).toEqual(['now', 'next', 'next', 'next']);
    await click('Las dos cosas');
    fireEvent.click(await screen.findByTestId('track-track01'));
    expect(await screen.findByText('Paso 3 de 5')).toBeTruthy();
    expect(segs()).toEqual(['done', 'done', 'now', 'next', 'next']);
    const nuevo = document.querySelector('[data-new]');
    expect(nuevo?.getAttribute('data-fx')).toBe('grow');
    expect(Array.from(document.querySelectorAll('[data-s]')).indexOf(nuevo!)).toBe(2);
  });

  it('las rutas van por campo, cada campo un grupo con nombre', async () => {
    render(<OnboardingScreen onDone={() => {}} />);
    await click('Aprender');
    const programacion = await screen.findByRole('group', { name: 'Programación' });
    expect(programacion).toContainElement(await screen.findByTestId('track-track01'));
    expect(screen.getByRole('group', { name: 'Desarrollo de software' })).toContainElement(screen.getByTestId('track-track04'));
  });

  it('volver no pierde lo elegido; en el primer paso no hay volver', async () => {
    render(<OnboardingScreen onDone={() => {}} />);
    expect(screen.queryByRole('button', { name: /Volver/ })).toBeNull();
    await click('Certificarme');
    fireEvent.click(await screen.findByTestId('track-track04'));
    await screen.findByText(/¿Cuánto sabes ya de/);
    await click(/Volver/);
    expect(await screen.findByTestId('track-track04')).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByTestId('track-track01')).toHaveAttribute('aria-pressed', 'false');
    await click(/Volver/);
    expect(await screen.findByRole('button', { name: 'Certificarme' })).toHaveAttribute('aria-pressed', 'true');
  });

  it('volver a «Aprender» suelta la certificación elegida', async () => {
    render(<OnboardingScreen onDone={() => {}} />);
    await click('Las dos cosas');
    fireEvent.click(await screen.findByTestId('track-track01'));
    fireEvent.click(await screen.findByTestId('cert-track09'));
    await screen.findByText(/¿Cuánto sabes ya de/);
    await click(/Volver/); // certificación
    await click(/Volver/); // ruta
    await click(/Volver/); // objetivo
    await click('Aprender');
    fireEvent.click(await screen.findByTestId('track-track01'));
    await click('Empiezo de cero'); // experiencia
    await click('Empiezo de cero'); // sin prueba
    await waitFor(() => expect(updateMe).toHaveBeenCalled());
    expect(updateMe.mock.calls[0][0].target_certification_id).toBeUndefined();
    expect(useAppStore.getState().user.targetCertificationId).toBeNull();
  });

  it('cambiar de ruta suelta la certificación de la anterior', async () => {
    render(<OnboardingScreen onDone={() => {}} />);
    await click('Las dos cosas');
    fireEvent.click(await screen.findByTestId('track-track01'));
    fireEvent.click(await screen.findByTestId('cert-track09'));
    await screen.findByText(/¿Cuánto sabes ya de/);
    await click(/Volver/);
    await click(/Volver/);
    fireEvent.click(await screen.findByTestId('track-track04'));
    await click('Algo he visto');
    await click('Hacer la prueba');
    await waitFor(() => expect(updateMe).toHaveBeenCalled());
    expect(updateMe.mock.calls[0][0]).toMatchObject({ target_track_id: 'track04' });
    expect(updateMe.mock.calls[0][0].target_certification_id).toBeUndefined();
  });

  it('las teclas 1–9 eligen en los pasos de baldosas sueltas; ← vuelve', async () => {
    render(<OnboardingScreen onDone={() => {}} />);
    fireEvent.keyDown(window, { key: '2' }); // Certificarme
    await screen.findByTestId('track-track01');
    expect(screen.getByText('Paso 2 de 4')).toBeTruthy();
    fireEvent.keyDown(window, { key: 'ArrowLeft' });
    expect(await screen.findByRole('button', { name: 'Certificarme' })).toHaveAttribute('aria-pressed', 'true');
  });
});
