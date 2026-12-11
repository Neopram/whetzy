package app.whetzy;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;

import androidx.lifecycle.Lifecycle;
import androidx.test.core.app.ActivityScenario;

import org.junit.Test;

/**
 * Android host lifecycle contract.
 *
 * This verifies that the Capacitor Activity survives a CREATED -> RESUMED
 * transition and Activity recreation. It does not claim that JavaScript exam
 * state is restored, that physical keyboard/safe-area behavior is correct, or
 * that native FCM notifications are wired.
 */
public final class NativeLifecycleTest {

    @Test
    public void mainActivitySurvivesBackgroundForegroundAndRecreation() {
        try (ActivityScenario<MainActivity> scenario = ActivityScenario.launch(MainActivity.class)) {
            scenario.onActivity(activity -> {
                assertNotNull("MainActivity must have a window while resumed", activity.getWindow());
                assertFalse("MainActivity must not be finishing at launch", activity.isFinishing());
            });

            // CREATED models the Activity leaving the foreground. Returning to
            // RESUMED models the host's foreground lifecycle transition.
            scenario.moveToState(Lifecycle.State.CREATED);
            scenario.moveToState(Lifecycle.State.RESUMED);
            scenario.recreate();

            scenario.onActivity(activity -> {
                assertNotNull("recreated MainActivity must have a window", activity.getWindow());
                assertFalse("recreated MainActivity must remain active", activity.isFinishing());
                assertEquals(Lifecycle.State.RESUMED, activity.getLifecycle().getCurrentState());
            });
        }
    }
}
