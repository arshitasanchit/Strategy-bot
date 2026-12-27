package com.strategybot.android

import org.junit.Assert.assertEquals
import org.junit.Test
import java.math.BigDecimal

class MetricsTest {
    @Test
    fun rankingUsesPnlPerCapitalThenRisk() {
        val low = candidate("low", "10")
        val high = candidate("high", "30")
        val risky = candidate("risky", "30", drawdown = "5")

        val ranked = rankCandidates(listOf(low, risky, high))
        assertEquals(listOf("high", "risky", "low"), ranked.map { it.candidateId })
    }

    private fun candidate(candidateId: String, pnl: String, drawdown: String = "0"): CandidateMetrics {
        return CandidateMetrics(
            candidateId = candidateId,
            symbol = candidateId,
            netPnlAfterCosts = BigDecimal(pnl),
            maxDrawdown = BigDecimal(drawdown),
            capitalRequired = BigDecimal("1000"),
            liquidityScore = BigDecimal.ONE,
            dataQuality = "synthetic"
        )
    }
}
