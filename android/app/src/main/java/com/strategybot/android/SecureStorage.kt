package com.strategybot.android

import android.content.Context
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey

class SecureStorage(context: Context) {
    private val preferences = EncryptedSharedPreferences.create(
        context,
        "strategy_bot_secure_prefs",
        MasterKey.Builder(context)
            .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
            .build(),
        EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
        EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
    )

    fun getApiKey(): String? = preferences.getString(KEY_API_KEY, null)

    fun setApiKey(value: String) {
        preferences.edit().putString(KEY_API_KEY, value).apply()
    }

    fun getClientCode(): String? = preferences.getString(KEY_CLIENT_CODE, null)

    fun setClientCode(value: String) {
        preferences.edit().putString(KEY_CLIENT_CODE, value).apply()
    }

    fun getJwtToken(): String? = preferences.getString(KEY_JWT_TOKEN, null)

    fun getRefreshToken(): String? = preferences.getString(KEY_REFRESH_TOKEN, null)

    fun getFeedToken(): String? = preferences.getString(KEY_FEED_TOKEN, null)

    fun saveSession(jwtToken: String, refreshToken: String, feedToken: String) {
        preferences.edit()
            .putString(KEY_JWT_TOKEN, jwtToken)
            .putString(KEY_REFRESH_TOKEN, refreshToken)
            .putString(KEY_FEED_TOKEN, feedToken)
            .apply()
    }

    fun clearSession() {
        preferences.edit()
            .remove(KEY_JWT_TOKEN)
            .remove(KEY_REFRESH_TOKEN)
            .remove(KEY_FEED_TOKEN)
            .apply()
    }

    private companion object {
        const val KEY_API_KEY = "angel_one_api_key"
        const val KEY_CLIENT_CODE = "angel_one_client_code"
        const val KEY_JWT_TOKEN = "angel_one_jwt_token"
        const val KEY_REFRESH_TOKEN = "angel_one_refresh_token"
        const val KEY_FEED_TOKEN = "angel_one_feed_token"
    }
}
