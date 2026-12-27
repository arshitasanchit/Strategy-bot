package com.strategybot.android

import org.junit.Assert.assertTrue
import org.junit.Test
import java.math.BigDecimal

class PaperBrokerTest {
    @Test
    fun shortLossIsMarkedAndRealized() {
        val broker = PaperBroker(BigDecimal("10000"))
        broker.sellShort("ABC", 1, BigDecimal("100"))
        assertDecimal("10100", broker.cash)
        assertDecimal("10000", broker.snapshot()["equity"] as BigDecimal)

        broker.mark("ABC", BigDecimal("120"))
        assertDecimal("-20", broker.snapshot()["unrealized_pnl"] as BigDecimal)

        broker.buyToCover("ABC", 1, BigDecimal("120"))
        assertDecimal("-20", broker.realizedPnl)
        assertTrue(broker.positions.isEmpty())
    }

    @Test
    fun longAndShortCannotBeMixed() {
        val broker = PaperBroker(BigDecimal("10000"))
        broker.buy("ABC", 1, BigDecimal("100"))
        try {
            broker.sellShort("ABC", 1, BigDecimal("100"))
            throw AssertionError("expected IllegalArgumentException")
        } catch (expected: IllegalArgumentException) {
            assertTrue(expected.message!!.contains("position is long"))
        }
    }

    @Test
    fun repeatingAverageEntryPriceIsRounded() {
        val broker = PaperBroker(BigDecimal("10000"))
        broker.buy("ABC", 1, BigDecimal("100.01"))
        broker.buy("ABC", 2, BigDecimal("100.02"))
        assertDecimal("100.0166666667", broker.positions["ABC"]!!.entryPrice)

        val shortBroker = PaperBroker(BigDecimal("10000"))
        shortBroker.sellShort("ABC", 1, BigDecimal("100.01"))
        shortBroker.sellShort("ABC", 2, BigDecimal("100.02"))
        assertDecimal("100.0166666667", shortBroker.positions["ABC"]!!.entryPrice)
    }

    private fun assertDecimal(expected: String, actual: BigDecimal) {
        assertTrue("expected $expected but was $actual", BigDecimal(expected).compareTo(actual) == 0)
    }
}
