package com.strategybot.android

import java.math.BigDecimal
import java.util.concurrent.ArrayBlockingQueue
import java.util.concurrent.BlockingQueue
import java.util.concurrent.Callable
import java.util.concurrent.SynchronousQueue
import java.util.concurrent.ThreadPoolExecutor
import java.util.concurrent.TimeUnit

data class PaperRun(
    val candidateId: String,
    val symbol: String,
    val side: String,
    val quantity: Int,
    val entryPrice: BigDecimal,
    val exitPrice: BigDecimal,
    val costs: BigDecimal = BigDecimal.ZERO,
    val capitalRequired: BigDecimal = BigDecimal.ONE,
    val liquidityScore: BigDecimal = BigDecimal.ONE,
    val dataQuality: String = "synthetic"
) {
    init {
        require(side == "long" || side == "short") { "side must be long or short" }
        require(quantity > 0) { "quantity must be positive" }
        require(entryPrice.signum() > 0 && exitPrice.signum() > 0) { "prices must be positive" }
        require(costs.signum() >= 0) { "costs cannot be negative" }
        require(capitalRequired.signum() > 0) { "capital required must be positive" }
        require(liquidityScore.signum() >= 0) { "liquidity score cannot be negative" }
        require(dataQuality.isNotBlank()) { "data quality is required" }
    }
}

class PaperRunner(
    private val maxConcurrentRuns: Int = 2,
    private val maxQueueSize: Int = 20,
    startingCash: BigDecimal = BigDecimal("100000"),
    private val riskLimits: RiskLimits = RiskLimits()
) {
    private val broker = PaperBroker(startingCash)
    private val lock = Any()
    private var dailyPnl = BigDecimal.ZERO
    private var tradeCount = 0
    private val executor: ThreadPoolExecutor

    init {
        require(maxConcurrentRuns > 0)
        require(maxQueueSize >= 0)
        val workQueue: BlockingQueue<Runnable> = if (maxQueueSize == 0) {
            SynchronousQueue()
        } else {
            ArrayBlockingQueue(maxQueueSize)
        }
        executor = ThreadPoolExecutor(
            maxConcurrentRuns,
            maxConcurrentRuns,
            0L,
            TimeUnit.MILLISECONDS,
            workQueue
        )
    }

    fun runBatch(runs: List<PaperRun>): List<CandidateMetrics> {
        require(runs.size <= maxConcurrentRuns + maxQueueSize) { "batch exceeds finite capacity and queue" }
        val futures = runs.map { run -> executor.submit(Callable { executeRun(run) }) }
        return rankCandidates(futures.map { it.get() })
    }

    fun brokerSnapshot(): Map<String, Any> = synchronized(lock) { broker.snapshot() }

    fun riskSnapshot(): Map<String, Any> = synchronized(lock) {
        mapOf(
            "daily_pnl" to dailyPnl,
            "trade_count" to tradeCount,
            "max_position_capital" to riskLimits.maxPositionCapital,
            "max_daily_loss" to riskLimits.maxDailyLoss,
            "max_trades_per_day" to riskLimits.maxTradesPerDay
        )
    }

    fun close() {
        executor.shutdown()
    }

    private fun executeRun(run: PaperRun): CandidateMetrics = synchronized(lock) {
        try {
            riskLimits.validateCapital(run.capitalRequired)
            require(tradeCount < riskLimits.maxTradesPerDay) { "daily trade limit reached" }
            require(dailyPnl.add(riskLimits.maxDailyLoss).signum() > 0) { "daily loss limit reached" }
            val quantity = BigDecimal.valueOf(run.quantity.toLong())
            val grossPnl = when (run.side) {
                "long" -> {
                    broker.buy(run.symbol, run.quantity, run.entryPrice)
                    broker.mark(run.symbol, run.exitPrice)
                    broker.sell(run.symbol, run.quantity, run.exitPrice)
                    run.exitPrice.subtract(run.entryPrice).multiply(quantity)
                }
                "short" -> {
                    broker.sellShort(run.symbol, run.quantity, run.entryPrice)
                    broker.mark(run.symbol, run.exitPrice)
                    broker.buyToCover(run.symbol, run.quantity, run.exitPrice)
                    run.entryPrice.subtract(run.exitPrice).multiply(quantity)
                }
                else -> throw IllegalArgumentException("side must be long or short")
            }
            val netPnl = grossPnl.subtract(run.costs)
            dailyPnl = dailyPnl.add(netPnl)
            tradeCount += 1
            CandidateMetrics(
                candidateId = run.candidateId,
                symbol = run.symbol,
                netPnlAfterCosts = netPnl,
                maxDrawdown = if (netPnl.signum() < 0) netPnl.abs() else BigDecimal.ZERO,
                capitalRequired = run.capitalRequired,
                liquidityScore = run.liquidityScore,
                dataQuality = run.dataQuality
            )
        } catch (error: Exception) {
            CandidateMetrics(
                candidateId = run.candidateId,
                symbol = run.symbol,
                netPnlAfterCosts = BigDecimal.ZERO,
                maxDrawdown = BigDecimal.ZERO,
                capitalRequired = run.capitalRequired,
                liquidityScore = run.liquidityScore,
                dataQuality = "error: ${error.message ?: "unknown"}"
            )
        }
    }
}
