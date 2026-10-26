/**
 * Dónde se vende (ADR-77, 2026-10-26). Un solo código para la web y para las
 * apps de App Store y Google Play (Capacitor), con dos vías de pago:
 *
 *  - `web`: Paddle, por `/checkout` (H.29, `lib/paddle.ts`).
 *  - `store`: la compra de la tienda vía RevenueCat (ADR-74). Hasta que exista
 *    su cliente, la app no vende nada: la guía 3.1.1 de Apple y la política de
 *    pagos de Google Play no dejan vender ni enlazar a un pago fuera de la tienda.
 *
 * Toda pantalla que venda pregunta aquí; ninguna llama a `checkoutHref` por su
 * cuenta (lo vigila `billing.appNativa.test.tsx`). El backend ya distingue la
 * vía de cada plan (`users.subscription_provider`).
 */
import { Capacitor } from '@capacitor/core';
import { checkoutHref, type PaddlePlan } from '../paddle';

export type BillingRail = 'web' | 'store';

export function billingRail(): BillingRail {
  return Capacitor.isNativePlatform() ? 'store' : 'web';
}

/** Si esta plataforma puede vender hoy. En la tienda, no hasta RevenueCat. */
export function canSell(): boolean {
  return billingRail() === 'web';
}

/** El enlace para comprar `plan`, o `null` donde no se vende. */
export function purchaseHref(plan: PaddlePlan, trackId?: string): string | null {
  return canSell() ? checkoutHref(plan, trackId) : null;
}
