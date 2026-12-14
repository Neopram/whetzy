# QA-18-002 — Android native entry point and Activity lifecycle

**Case state:** `EXISTING_NOT_RUN`. The two Android instrumentation suites below are present in the inspected repository SHA; neither was executed in deferred construction mode.

## Implemented and authored contracts

- `frontend/android/app/src/main/AndroidManifest.xml` declares the exported `.MainActivity`, launcher action, `whetzy://` custom scheme, and verified HTTPS filters for `whetzy.com` and `www.whetzy.com`.
- `frontend/android/app/src/androidTest/java/app/whetzy/NativeEntryPointTest.java` covers native host launch and PackageManager resolution for the custom scheme and both HTTPS hosts.
- `frontend/android/app/src/androidTest/java/app/whetzy/NativeLifecycleTest.java` covers the Activity entering `CREATED`, returning to `RESUMED`, recreation, a live window and non-finishing state.
- `frontend/android/app/build.gradle` configures `AndroidJUnitRunner` and AndroidX instrumentation dependencies.

## Explicit non-claims / remaining work

This is Android instrumentation source, not a device-run result or release approval. The tests do **not** prove the JavaScript Capacitor `backButton` listener in a real WebView, post-process-death restoration of JS/IndexedDB state, physical keyboard behavior, non-zero status/navigation-bar safe-area insets, or native FCM delivery.

The current app is Web Push only: `usePushNotifications` is browser-side, `google-services.json` is absent, and `POST_NOTIFICATIONS` is not declared. No native notification-permission test is appropriate until a native push capability is implemented and its permission contract is approved. iOS remains separate: the inspected Xcode project has no XCTest/XCUITest target.

Therefore QA-18-002 is `EXISTING_NOT_RUN` for the precisely scoped manifest/entry-point/Activity-host instrumentation contract only. Broader Android device acceptance and QA-18-003 iOS acceptance remain open. FX-MOBILE remains `TO_AUTHOR` because its cross-platform/device matrix is not complete.
