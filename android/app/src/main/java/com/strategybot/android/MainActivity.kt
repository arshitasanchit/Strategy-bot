package com.strategybot.android

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.text.InputType
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.math.BigDecimal

class MainActivity : Activity() {
    private lateinit var statusText: TextView
    private lateinit var candidatesText: TextView
    private lateinit var apiKeyInput: EditText
    private lateinit var demoButton: Button
    private lateinit var secureStorage: SecureStorage
    private var sessionManager: SessionManager? = null
    private var pendingSessionManager: SessionManager? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        secureStorage = SecureStorage(this)
        val scroll = ScrollView(this).apply { setFillViewport(true) }
        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(24, 24, 24, 24)
        }
        val title = TextView(this).apply {
            text = "Strategy-bot Android"
            textSize = 24f
        }
        apiKeyInput = EditText(this).apply {
            hint = "Angel One API key"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
            setSingleLine(true)
        }
        secureStorage.getApiKey()?.let { key ->
            if (key.isNotBlank()) {
                apiKeyInput.setText(key)
                sessionManager = SessionManager(AngelOneClient(key), secureStorage)
            }
        }
        val loginButton = Button(this).apply {
            text = "Login & Resync"
            setOnClickListener { startLogin() }
        }
        demoButton = Button(this).apply {
            text = "Run paper demo"
            setOnClickListener { runDemo() }
        }
        statusText = TextView(this).apply {
            text = "Status: not configured"
            textSize = 16f
        }
        candidatesText = TextView(this).apply {
            text = "Candidates: none"
            textSize = 16f
        }
        layout.addView(title)
        layout.addView(apiKeyInput)
        layout.addView(loginButton)
        layout.addView(demoButton)
        layout.addView(statusText)
        layout.addView(candidatesText)
        scroll.addView(layout)
        setContentView(scroll)
        handleIntent(intent)
    }

    override fun onResume() {
        super.onResume()
        refreshStatus()
    }

    override fun onNewIntent(intent: Intent?) {
        super.onNewIntent(intent)
        if (intent != null) {
            setIntent(intent)
            handleIntent(intent)
        }
    }

    private fun startLogin() {
        val key = apiKeyInput.text.toString().trim()
        if (key.isBlank()) {
            statusText.text = "Enter API key first"
            return
        }
        secureStorage.setApiKey(key)
        val current = sessionManager ?: pendingSessionManager
        val loginManager = if (current != null && current.apiKey == key) {
            current
        } else {
            SessionManager(AngelOneClient(key), secureStorage)
        }
        pendingSessionManager = loginManager
        try {
            startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(loginManager.loginUrl())))
        } catch (error: Exception) {
            statusText.text = "Login failed: ${error.message}"
        }
    }

    private fun runDemo() {
        val runner = PaperRunner(maxConcurrentRuns = 2, maxQueueSize = 4)
        val runs = listOf(
            PaperRun(
                candidateId = "AND-CE-1",
                symbol = "NIFTY-CE",
                side = "short",
                quantity = 1,
                entryPrice = BigDecimal("100"),
                exitPrice = BigDecimal("90"),
                costs = BigDecimal("5"),
                capitalRequired = BigDecimal("10000"),
                liquidityScore = BigDecimal("0.9")
            ),
            PaperRun(
                candidateId = "AND-CE-2",
                symbol = "BANKNIFTY-CE",
                side = "long",
                quantity = 1,
                entryPrice = BigDecimal("80"),
                exitPrice = BigDecimal("95"),
                costs = BigDecimal("5"),
                capitalRequired = BigDecimal("8000"),
                liquidityScore = BigDecimal("0.8")
            )
        )
        demoButton.isEnabled = false
        Thread {
            try {
                val results = runner.runBatch(runs)
                runOnUiThread {
                    candidatesText.text = results.joinToString("\n") { result ->
                        "${result.candidateId}: ${result.netPnlAfterCosts} | ${result.dataQuality}"
                    }
                }
            } catch (error: Exception) {
                runOnUiThread { candidatesText.text = "Paper run failed: ${error.message}" }
            } finally {
                runner.close()
                runOnUiThread { demoButton.isEnabled = true }
            }
        }.start()
    }

    private fun handleIntent(intent: Intent?) {
        val data = intent?.data ?: return
        if (data.scheme != "strategybot" || data.host != "auth") return
        val authToken = data.getQueryParameter("auth_token") ?: return
        val feedToken = data.getQueryParameter("feed_token") ?: ""
        val manager = pendingSessionManager ?: sessionManager ?: createSessionManager() ?: return
        Thread {
            try {
                manager.completeLogin(authToken, feedToken)
                runOnUiThread {
                    sessionManager = manager
                    pendingSessionManager = null
                    statusText.text = "Status: logged in; resync complete"
                }
            } catch (error: Exception) {
                runOnUiThread { statusText.text = "Login/resync failed: ${error.message}" }
            }
        }.start()
    }

    private fun createSessionManager(): SessionManager? {
        val key = apiKeyInput.text.toString().trim().ifBlank { secureStorage.getApiKey().orEmpty() }
        if (key.isBlank()) return null
        secureStorage.setApiKey(key)
        return SessionManager(AngelOneClient(key), secureStorage).also { sessionManager = it }
    }

    private fun refreshStatus() {
        val manager = sessionManager
        if (manager == null) {
            statusText.text = "Status: not configured"
            return
        }
        statusText.text = "Status: checking..."
        Thread {
            val status = try {
                manager.status()
            } catch (error: Exception) {
                "error: ${error.message ?: "unknown"}"
            }
            runOnUiThread { statusText.text = "Status: $status" }
        }.start()
    }
}
