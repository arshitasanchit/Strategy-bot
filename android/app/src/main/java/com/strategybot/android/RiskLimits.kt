package com.strategybot.android

import java.math.BigDecimal

data class RiskLimits(
    val maxPositionCapital: BigDecimal = BigDecimal("10000"),
    val maxDailyLoss: BigDecimal = BigDecimal("5000"),
    val maxTradesPerDay: Int = 50
) {
    init {
        require(maxPositionCapital.signum() > 0)
        require(maxDailyLoss.signum() > 0)
        require(maxTradesPerDay > 0)
    }

    fun validateCapital(capitalRequired: BigDecimal) {
        require(capitalRequired <= maxPositionCapital) { "position capital exceeds risk limit" }
    }
}
