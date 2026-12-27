package com.strategybot.android

import android.content.Context
import android.net.wifi.WifiManager
import android.util.Patterns
import java.net.HttpURLConnection
import java.net.Inet4Address
import java.net.NetworkInterface
import java.net.URL

data class ClientIdentity(
    val localIp: String,
    val publicIp: String,
    val macAddress: String
)

class DeviceIdentity(context: Context) {
    private val applicationContext = context.applicationContext

    fun resolve(): ClientIdentity = ClientIdentity(
        localIp = detectLocalIp(),
        publicIp = detectPublicIp(),
        macAddress = detectMacAddress()
    )

    private fun detectLocalIp(): String {
        try {
            val interfaces = NetworkInterface.getNetworkInterfaces() ?: return "127.0.0.1"
            for (networkInterface in interfaces) {
                if (!networkInterface.isUp || networkInterface.isLoopback) continue
                val addresses = networkInterface.inetAddresses
                while (addresses.hasMoreElements()) {
                    val address = addresses.nextElement()
                    if (address is Inet4Address && !address.isLoopbackAddress && !address.isLinkLocalAddress) {
                        return address.hostAddress
                    }
                }
            }
        } catch (_: Exception) {
        }
        return "127.0.0.1"
    }

    private fun detectPublicIp(): String {
        val connection = URL("https://api.ipify.org").openConnection() as HttpURLConnection
        try {
            connection.connectTimeout = 10000
            connection.readTimeout = 10000
            connection.setRequestProperty("Accept", "text/plain")
            val value = connection.inputStream.bufferedReader().use { it.readText() }.trim()
            if (!value.contains(".") || !Patterns.IP_ADDRESS.matcher(value).matches()) {
                throw AngelOneError("CLIENT_IDENTITY_ERROR", "could not detect public IPv4")
            }
            return value
        } catch (error: AngelOneError) {
            throw error
        } catch (_: Exception) {
            throw AngelOneError("CLIENT_IDENTITY_ERROR", "could not detect public IPv4")
        } finally {
            connection.disconnect()
        }
    }

    private fun detectMacAddress(): String {
        try {
            val wifiManager = applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager
            val address = wifiManager.connectionInfo.macAddress
            if (!address.isNullOrBlank() && address != "02:00:00:00:00:00") {
                return address
            }
        } catch (_: Exception) {
        }
        return "02:00:00:00:00:00"
    }
}
