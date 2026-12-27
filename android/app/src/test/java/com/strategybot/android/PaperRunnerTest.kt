package com.strategybot.android

import org.junit.Test
import java.math.BigDecimal

class PaperRunnerTest {
    @Test(expected = IllegalArgumentException::class)
    fun batchExceedingFiniteCapacityIsRejected() {
        val runner = PaperRunner(maxConcurrentRuns = 1, maxQueueSize = 1)
        try {
            runner.runBatch(
                List(3) { index ->
                    PaperRun(
                        candidateId = "run-$index",
                        symbol = "ABC",
                        side = "long",
                        quantity = 1,
                        entryPrice = BigDecimal("100"),
                        exitPrice = BigDecimal("101")
                    )
                }
            )
        } finally {
            runner.close()
        }
    }
}
