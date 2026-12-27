package com.strategybot.android

import android.app.Activity
import android.os.Bundle
import android.text.InputType
import android.view.WindowManager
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
    private lateinit var clientCodeInput: EditText
    private lateinit var pinInput: EditText
    private lateinit var totpInput: EditText
    private lateinit var exchangeInput: EditText
    private lateinit var tradingSymbolInput: EditText
    private lateinit var symbolTokenInput: EditText
    private lateinit var loginButton: Button
    private lateinit var liveButton: Button
    private lateinit var demoButton: Button
    private lateinit var secureStorage: SecureStorage
    private var sessionManager: SessionManager? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.clearFlags(WindowManager.LayoutParams.FLAG_SECURE)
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
        clientCodeInput = EditText(this).apply {
            hint = "Angel One Client ID"
            inputType = InputType.TYPE_CLASS_TEXT
            setSingleLine(true)
        }
        pinInput = EditText(this).apply {
            hint = "Angel One PIN"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
            setSingleLine(true)
        }
        totpInput = EditText(this).apply {
            hint = "TOTP code"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
            setSingleLine(true)
        }
        exchangeInput = EditText(this).apply {
            hint = "Exchange"
            setText("NSE")
            setSingleLine(true)
        }
        tradingSymbolInput = EditText(this).apply {
            hint = "Trading symbol"
            setText("Nifty 50")
            setSingleLine(true)
        }
        symbolTokenInput = EditText(this).apply {
            hint = "Symbol token"
            setText("99926000")
            setSingleLine(true)
        }
        secureStorage.getApiKey()?.let { key ->
            if (key.isNotBlank()) {
                apiKeyInput.setText(key)
                clientCodeInput.setText(secureStorage.getClientCode().orEmpty())
                sessionManager = SessionManager(AngelOneClient(key), secureStorage)
            }
        }
        if (apiKeyInput.text.isBlank()) {
            clientCodeInput.setText(secureStorage.getClientCode().orEmpty())
        }
        loginButton = Button(this).apply {
            text = "Login & Resync"
            setOnClickListener { startLogin() }
        }
        liveButton = Button(this).apply {
            text = "Run live paper"
            setOnClickListener { startLivePaper() }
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
        layout.addView(clientCodeInput)
        layout.addView(pinInput)
        layout.addView(totpInput)
        layout.addView(loginButton)
        layout.addView(exchangeInput)
        layout.addView(tradingSymbolInput)
        layout.addView(symbolTokenInput)
        layout.addView(liveButton)
        layout.addView(demoButton)
        layout.addView(statusText)
        layout.addView(candidatesText)
        scroll.addView(layout)
        setContentView(scroll)
    }

    override fun onResume() {
        super.onResume()
        window.clearFlags(WindowManager.LayoutParams.FLAG_SECURE)
        refreshStatus()
    }

    private fun startLogin() {
        val key = apiKeyInput.text.toString().trim()
        val clientCode = clientCodeInput.text.toString().trim()
        val pin = pinInput.text.toString()
        val totp = totpInput.text.toString()
        if (key.isBlank() || clientCode.isBlank() || pin.isBlank() || totp.isBlank()) {
            statusText.text = "Enter API key, Client ID, PIN and TOTP"
            return
        }
        secureStorage.setApiKey(key)
        secureStorage.setClientCode(clientCode)
        val manager = SessionManager(AngelOneClient(key), secureStorage)
        sessionManager = manager
        pinInput.setText("")
        totpInput.setText("")
        loginButton.isEnabled = false
        statusText.text = "Status: logging in..."
        Thread {
            try {
                val identity = DeviceIdentity(applicationContext).resolve()
                manager.loginByPassword(clientCode, pin, totp, identity)
                runOnUiThread {
                    statusText.text = "Status: logged in; resync complete"
                    loginButton.isEnabled = true
                }
            } catch (error: Exception) {
                runOnUiThread {
                    statusText.text = "Login failed: ${error.message}"
                    loginButton.isEnabled = true
                }
            }
        }.start()
    }

    private fun startLivePaper() {
        val manager = sessionManager
        if (manager == null) {
            candidatesText.text = "Login required for live paper"
            return
        }
        val exchange = exchangeInput.text.toString().trim().uppercase()
        val tradingSymbol = tradingSymbolInput.text.toString().trim()
        val symbolToken = symbolTokenInput.text.toString().trim()
        if (exchange.isBlank() || tradingSymbol.isBlank() || symbolToken.isBlank()) {
            candidatesText.text = "Enter exchange, trading symbol and token"
            return
        }
        liveButton.isEnabled = false
        candidatesText.text = "Live paper started..."
        Thread {
            try {
                val identity = DeviceIdentity(applicationContext).resolve()
                val entry = manager.getLiveLtp(exchange, tradingSymbol, symbolToken, identity)
                Thread.sleep(1100)
                val exit = manager.getLiveLtp(exchange, tradingSymbol, symbolToken, identity)
                val run = PaperRun(
                    candidateId = "LIVE-1",
                    symbol = tradingSymbol,
                    side = "long",
                    quantity = 1,
                    entryPrice = entry,
                    exitPrice = exit,
                    dataQuality = "live"
                )
                val runner = PaperRunner(maxConcurrentRuns = 1, maxQueueSize = 1)
                val results = try {
                    runner.runBatch(listOf(run))
                } finally {
                    runner.close()
                }
                val result = results.first()
                runOnUiThread {
                    candidatesText.text = "LIVE-1: ${result.netPnlAfterCosts} | live | $entry → $exit"
                }
            } catch (error: Exception) {
                runOnUiThread { candidatesText.text = "Live paper failed: ${error.message}" }
            } finally {
                runOnUiThread { liveButton.isEnabled = true }
            }
        }.start()
    }

    private fun runDemo() {
        demoButton.isEnabled = false
        candidatesText.text = "Paper run started..."
        var runner: PaperRunner? = null
        try {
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
            val activeRunner = PaperRunner(maxConcurrentRuns = 2, maxQueueSize = 4)
            runner = activeRunner
            Thread {
                try {
                    val results = activeRunner.runBatch(runs)
                    runOnUiThread {
                        candidatesText.text = results.joinToString("\n") { result ->
                            "${result.candidateId}: ${result.netPnlAfterCosts} | ${result.dataQuality}"
                        }
                    }
                } catch (error: Exception) {
                    runOnUiThread { candidatesText.text = "Paper run failed: ${error.message}" }
                } finally {
                    activeRunner.close()
                    runOnUiThread { demoButton.isEnabled = true }
                }
            }.start()
        } catch (error: Exception) {
            runner?.close()
            candidatesText.text = "Paper run failed: ${error.message}"
            demoButton.isEnabled = true
        }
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
