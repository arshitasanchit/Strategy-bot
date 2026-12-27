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
    private val baseUrl: String = "https://apiconnect.angelone.in"
) {
    fun getProfile(jwtToken: String): JSONObject {
        val connection = URL("$baseUrl/rest/secure/angelbroking/user/v1/getProfile")
            .openConnection() as HttpURLConnection
        try {
            connection.requestMethod = "GET"
            connection.connectTimeout = 10000
            connection.readTimeout = 10000
            connection.setRequestProperty("Accept", "application/json")
            connection.setRequestProperty("X-UserType", "USER")
            connection.setRequestProperty("X-SourceID", "WEB")
            connection.setRequestProperty("X-PrivateKey", apiKey)
            connection.setRequestProperty("Authorization", "Bearer $jwtToken")
            val responseCode = connection.responseCode
            val stream = if (responseCode in 200..299) connection.inputStream else connection.errorStream
            val body = stream?.bufferedReader()?.use { it.readText() } ?: "{}"
            val json = JSONObject(body)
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
