package com.strategybot.android

import java.net.URLEncoder

class SessionManager(
    private val client: AngelOneClient,
    private val storage: SecureStorage
) {
    private var jwtToken: String? = storage.getJwtToken()
    private var feedToken: String? = storage.getFeedToken()

    val apiKey: String
        get() = client.apiKey

    fun loginUrl(): String {
        val query = listOf(
            "api_key" to client.apiKey,
            "redirect_url" to "strategybot://auth",
            "state" to "strategy-bot"
        ).joinToString("&") { (key, value) ->
            "${URLEncoder.encode(key, "UTF-8")}=${URLEncoder.encode(value, "UTF-8")}"
        }
        return "https://smartapi.angelone.in/publisher-login?$query"
    }

    fun completeLogin(authToken: String, feedToken: String) {
        require(authToken.isNotBlank()) { "auth token is required" }
        client.getProfile(authToken)
        jwtToken = authToken
        this.feedToken = feedToken
        storage.saveSession(authToken, feedToken)
    }

    fun resync() {
        val token = jwtToken ?: throw AngelOneError("AUTH_REQUIRED", "login is required before resync")
        client.getProfile(token)
    }

    fun status(): String {
        val token = jwtToken ?: return "not_configured"
        return try {
            client.getProfile(token)
            "logged_in"
        } catch (error: AngelOneError) {
            if (error.loggedOut) {
                jwtToken = null
                feedToken = null
                storage.clearSession()
                "logged_out"
            } else {
                "error: ${error.message}"
            }
        } catch (error: Exception) {
            "error: ${error.message ?: "unknown"}"
        }
    }
}
