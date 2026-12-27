package com.strategybot.android

class SessionManager(
    private val client: AngelOneClient,
    private val storage: SecureStorage
) {
    private var jwtToken: String? = storage.getJwtToken()
    private var refreshToken: String? = storage.getRefreshToken()
    private var feedToken: String? = storage.getFeedToken()

    val apiKey: String
        get() = client.apiKey

    fun loginByPassword(
        clientCode: String,
        pin: String,
        totp: String,
        identity: ClientIdentity
    ) {
        val data = client.loginByPassword(clientCode, pin, totp, identity)
        val authToken = data.optString("jwtToken")
        if (authToken.isBlank()) {
            throw AngelOneError("AUTH_RESPONSE", "token response is incomplete")
        }
        client.getProfile(authToken)
        jwtToken = authToken
        refreshToken = data.optString("refreshToken")
        feedToken = data.optString("feedToken")
        storage.saveSession(authToken, refreshToken.orEmpty(), feedToken.orEmpty())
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
                refreshToken = null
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
