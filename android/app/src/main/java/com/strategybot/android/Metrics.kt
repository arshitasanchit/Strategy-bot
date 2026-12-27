package com.strategybot.android

import java.math.BigDecimal
import java.math.RoundingMode

data class CandidateMetrics(
    val candidateId: String,
    val symbol: String,
    val netPnlAfterCosts: BigDecimal,
    val maxDrawdown: BigDecimal,
    val capitalRequired: BigDecimal,
    val liquidityScore: BigDecimal,
    val dataQuality: String
) {
    init {
        require(capitalRequired.signum() > 0) { "capital required must be positive" }
        require(maxDrawdown.signum() >= 0) { "max drawdown cannot be negative" }
        require(liquidityScore.signum() >= 0) { "liquidity score cannot be negative" }
        require(dataQuality.isNotBlank()) { "data quality is required" }
    }

    fun pnlPerCapital(): BigDecimal = netPnlAfterCosts.divide(capitalRequired, 10, RoundingMode.HALF_UP)

    fun toMap(): Map<String, Any> = mapOf(
        "candidate_id" to candidateId,
        "symbol" to symbol,
        "net_pnl_after_costs" to netPnlAfterCosts.toPlainString(),
        "max_drawdown" to maxDrawdown.toPlainString(),
        "capital_required" to capitalRequired.toPlainString(),
        "liquidity_score" to liquidityScore.toPlainString(),
        "pnl_per_capital" to pnlPerCapital().toPlainString(),
        "data_quality" to dataQuality
    )
}

fun rankCandidates(candidates: List<CandidateMetrics>): List<CandidateMetrics> = candidates.sortedWith(
    Comparator { left, right ->
        val pnlComparison = right.pnlPerCapital().compareTo(left.pnlPerCapital())
        if (pnlComparison != 0) {
            pnlComparison
        } else {
            val drawdownComparison = left.maxDrawdown.compareTo(right.maxDrawdown)
            if (drawdownComparison != 0) {
                drawdownComparison
            } else {
                val capitalComparison = left.capitalRequired.compareTo(right.capitalRequired)
                if (capitalComparison != 0) {
                    capitalComparison
                } else {
                    val liquidityComparison = right.liquidityScore.compareTo(left.liquidityScore)
                    if (liquidityComparison != 0) {
                        liquidityComparison
                    } else {
                        left.candidateId.compareTo(right.candidateId)
                    }
                }
            }
        }
    }
)
