package com.strategybot.android

import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.math.BigDecimal

@RunWith(AndroidJUnit4::class)
class PaperBrokerInstrumentedTest {
    @Test
    fun shortPositionWorksOnAndroidRuntime() {
        val broker = PaperBroker(BigDecimal("10000"))
        broker.sellShort("ABC", 1, BigDecimal("100"))
        broker.buyToCover("ABC", 1, BigDecimal("90"))

        assertTrue(BigDecimal("10").compareTo(broker.realizedPnl) == 0)
        assertTrue(broker.positions.isEmpty())
    }
}
