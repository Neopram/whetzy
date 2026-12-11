package app.whetzy;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.net.Uri;

import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;

import org.junit.Test;
import org.junit.runner.RunWith;

/**
 * Native Android entry-point contracts.
 *
 * These tests use only the installed test APK and manifest; they do not
 * connect to production services, request notification permission, or claim
 * full device lifecycle coverage. Back-stack, push-permission and keyboard
 * behavior remain separate device-matrix work.
 */
@RunWith(AndroidJUnit4.class)
public final class NativeEntryPointTest {

    @Test
    public void mainActivityCanLaunchAsTheNativeHost() {
        android.app.Instrumentation instrumentation = InstrumentationRegistry.getInstrumentation();
        Context target = instrumentation.getTargetContext();
        Intent launch = new Intent(target, MainActivity.class);
        launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK);

        Activity activity = instrumentation.startActivitySync(launch);
        try {
            assertNotNull("MainActivity must launch", activity);
            assertFalse("MainActivity must remain active after launch", activity.isFinishing());
            assertNotNull("Native host must have a window", activity.getWindow());
            assertEquals("app.whetzy", activity.getPackageName());
        } finally {
            if (activity != null) {
                instrumentation.runOnMainSync(activity::finish);
            }
        }
    }

    @Test
    public void customSchemeDeepLinkResolvesToMainActivity() {
        assertAppLinkResolves("whetzy://lesson/sk010101");
    }

    @Test
    public void verifiedHttpsDeepLinkResolvesToMainActivity() {
        assertAppLinkResolves("https://whetzy.com/lesson/sk010101");
    }

    @Test
    public void wwwHttpsDeepLinkResolvesToMainActivity() {
        assertAppLinkResolves("https://www.whetzy.com/lesson/sk010101");
    }

    private static void assertAppLinkResolves(String rawUri) {
        Context target = InstrumentationRegistry.getInstrumentation().getTargetContext();
        Intent intent = new Intent(Intent.ACTION_VIEW, Uri.parse(rawUri));
        intent.addCategory(Intent.CATEGORY_DEFAULT);
        intent.addCategory(Intent.CATEGORY_BROWSABLE);
        intent.setPackage(target.getPackageName());

        ResolveInfo resolved = target.getPackageManager().resolveActivity(
            intent,
            PackageManager.MATCH_DEFAULT_ONLY
        );
        assertNotNull("App link must resolve: " + rawUri, resolved);
        assertNotNull("Resolved activity metadata must exist: " + rawUri, resolved.activityInfo);
        assertEquals(MainActivity.class.getName(), resolved.activityInfo.name);
    }
}
