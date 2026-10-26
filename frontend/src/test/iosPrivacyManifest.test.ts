/**
 * ADR-77 (2026-10-26): el manifiesto de privacidad de iOS (obligatorio desde la
 * primavera de 2024) vivía solo como borrador en `docs/store/ios/`; el proyecto
 * de Xcode no lo llevaba y la app habría salido sin él. Ahora está en el target
 * (App/App) y en su fase Resources, y dice lo que la app envía de verdad: sin
 * SDK de errores en la app (Sentry solo corre en el servidor) y sin rastreo.
 */
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const IOS = join(__dirname, '..', '..', 'ios', 'App');
const pbxproj = readFileSync(join(IOS, 'App.xcodeproj', 'project.pbxproj'), 'utf8');

describe('iOS — PrivacyInfo.xcprivacy', () => {
  it('existe en el target y entra en el bundle', () => {
    expect(existsSync(join(IOS, 'App', 'PrivacyInfo.xcprivacy'))).toBe(true);
    const ref = pbxproj.match(/([0-9A-F]{24}) \/\* PrivacyInfo\.xcprivacy \*\/ = \{isa = PBXFileReference;[^}]*path = PrivacyInfo\.xcprivacy;/);
    expect(ref).not.toBeNull();
    const build = pbxproj.match(new RegExp(`([0-9A-F]{24}) /\\* PrivacyInfo\\.xcprivacy in Resources \\*/ = \\{isa = PBXBuildFile; fileRef = ${ref![1]} `));
    expect(build).not.toBeNull();
    const resources = pbxproj.slice(pbxproj.indexOf('/* Begin PBXResourcesBuildPhase section */'), pbxproj.indexOf('/* End PBXResourcesBuildPhase section */'));
    expect(resources).toContain(`${build![1]} /* PrivacyInfo.xcprivacy in Resources */`);
  });

  it('sin rastreo y sin declarar datos de errores que la app no envía', () => {
    const manifest = readFileSync(join(IOS, 'App', 'PrivacyInfo.xcprivacy'), 'utf8');
    expect(manifest).toMatch(/<key>NSPrivacyTracking<\/key>\s*<false\/>/);
    expect(manifest).not.toContain('NSPrivacyCollectedDataTypeCrashData');
    for (const type of ['EmailAddress', 'Name', 'UserID', 'ProductInteraction', 'OtherUserContent']) {
      expect(manifest).toContain(`NSPrivacyCollectedDataType${type}`);
    }
  });
});
