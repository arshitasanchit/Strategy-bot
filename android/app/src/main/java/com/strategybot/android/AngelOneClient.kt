package com.strategybot.android

import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

class AngelOneError(val code: String, message: String) : RuntimeException(
    if (code.isBlank()) message else "$code: $message"
) {
    val loggedOut: Boolean
        get() = code in logoutCodes

    companion object {
        private val logoutCodes = setOf(
            "AG8001",
            "AG8002",
            "AG8003",
            "AB1010",
            "AB1011",
            "AB8050",
            "AB8051"
        )
    }
}

class AngelOneClient(
    val apiKey: String,
    private val baseUrl: String = "https://apiconnect.angelone.in",
    identity: ClientIdentity? = null
) {
    private var identity: ClientIdentity? = identity

    fun loginByPassword(
        clientCode: String,
        pin: String,
        totp: String,
        identity: ClientIdentity
    ): JSONObject {
        if (clientCode.isBlank() || pin.isBlank() || totp.isBlank()) {
            throw AngelOneError("AUTH_REQUIRED", "Client ID, PIN and TOTP are required")
        }
        this.identity = identity
        val payload = JSONObject()
            .put("clientcode", clientCode)
            .put("password", pin)
            .put("totp", totp)
            .put("state", "strategy-bot")
        return request(
            "POST",
            "/rest/auth/angelbroking/user/v1/loginByPassword",
            payload.toString()
        )
    }

    fun getProfile(jwtToken: String): JSONObject = request(
        "GET",
        "/rest/secure/angelbroking/user/v1/getProfile",
        jwtToken = jwtToken
    )

    private fun request(
        method: String,
        path: String,
        body: String? = null,
        jwtToken: String? = null
    ): JSONObject {
        val connection = URL("$baseUrl$path").openConnection() as HttpURLConnection
        try {
            connection.requestMethod = method
            connection.connectTimeout = 10000
            connection.readTimeout = 10000
            connection.setRequestProperty("Accept", "application/json")
            connection.setRequestProperty("X-UserType", "USER")
            connection.setRequestProperty("X-SourceID", "WEB")
            connection.setRequestProperty("X-PrivateKey", apiKey)
            identity?.let {
                connection.setRequestProperty("X-ClientLocalIP", it.localIp)
                connection.setRequestProperty("X-ClientPublicIP", it.publicIp)
                connection.setRequestProperty("X-MACAddress", it.macAddress)
            }
            if (jwtToken != null) {
                connection.setRequestProperty("Authorization", "Bearer $jwtToken")
            }
            if (body != null) {
                connection.setRequestProperty("Content-Type", "application/json")
                connection.doOutput = true
                connection.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
            }
            val responseCode = connection.responseCode
            val stream = if (responseCode in 200..299) connection.inputStream else connection.errorStream
            val responseBody = stream?.bufferedReader()?.use { it.readText() } ?: "{}"
            val json = try {
                JSONObject(responseBody)
            } catch (_: Exception) {
                throw AngelOneError("INVALID_RESPONSE", "broker response is not valid JSON")
            }
            if (!json.optBoolean("status", false)) {
                throw AngelOneError(
                    json.optString("errorcode"),
                    json.optString("message", "request failed")
                )
            }
            return json.optJSONObject("data") ?: JSONObject()
        } finally {
            connection.disconnect()
        }
    }
}
