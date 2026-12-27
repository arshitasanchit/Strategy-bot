package com.strategybot.android

import android.content.Intent
import android.view.View
import android.view.ViewGroup
import android.view.WindowManager
import android.widget.Button
import android.widget.TextView
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class MainActivityInstrumentedTest {
    @Test
    fun demoButtonRunsPaperDemo() {
        val instrumentation = InstrumentationRegistry.getInstrumentation()
        val intent = Intent(instrumentation.targetContext, MainActivity::class.java)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        val activity = instrumentation.startActivitySync(intent)
        try {
            instrumentation.runOnMainSync {
                val demoButton = findView(activity.window.decorView) { view ->
                    view is Button && view.text.toString() == "Run paper demo"
                } as? Button
                assertNotNull(demoButton)
                demoButton!!.performClick()
            }

            val deadline = System.currentTimeMillis() + 15_000
            var candidatesText: String? = null
            while (System.currentTimeMillis() < deadline) {
                instrumentation.runOnMainSync {
                    candidatesText = findView(activity.window.decorView) { view ->
                        view is TextView && view.text.toString().contains("AND-CE-")
                    }?.let { (it as TextView).text.toString() }
                }
                if (candidatesText != null) break
                Thread.sleep(100)
            }

            assertNotNull(candidatesText)
            assertTrue(candidatesText!!.contains("synthetic"))
        } finally {
            instrumentation.runOnMainSync { activity.finish() }
        }
    }

    @Test
    fun livePaperRequiresLogin() {
        val instrumentation = InstrumentationRegistry.getInstrumentation()
        val intent = Intent(instrumentation.targetContext, MainActivity::class.java)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        val activity = instrumentation.startActivitySync(intent)
        try {
            instrumentation.runOnMainSync {
                val liveButton = findView(activity.window.decorView) { view ->
                    view is Button && view.text.toString() == "Run live paper"
                } as? Button
                assertNotNull(liveButton)
                liveButton!!.performClick()
            }
            instrumentation.runOnMainSync {
                val message = findView(activity.window.decorView) { view ->
                    view is TextView && view.text.toString().contains("Login required for live paper")
                } as? TextView
                assertNotNull(message)
            }
        } finally {
            instrumentation.runOnMainSync { activity.finish() }
        }
    }

    @Test
    fun screenshotsAreAllowed() {
        val instrumentation = InstrumentationRegistry.getInstrumentation()
        val intent = Intent(instrumentation.targetContext, MainActivity::class.java)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        val activity = instrumentation.startActivitySync(intent)
        try {
            var flags = 0
            instrumentation.runOnMainSync { flags = activity.window.attributes.flags }
            assertTrue((flags and WindowManager.LayoutParams.FLAG_SECURE) == 0)
        } finally {
            instrumentation.runOnMainSync { activity.finish() }
        }
    }

    private fun findView(root: View, predicate: (View) -> Boolean): View? {
        if (predicate(root)) return root
        if (root is ViewGroup) {
            for (index in 0 until root.childCount) {
                val match = findView(root.getChildAt(index), predicate)
                if (match != null) return match
            }
        }
        return null
    }
}
