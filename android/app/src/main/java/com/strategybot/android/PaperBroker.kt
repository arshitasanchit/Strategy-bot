package com.strategybot.android

import java.math.BigDecimal
import java.math.RoundingMode

data class PaperPosition(
    val symbol: String,
    val quantity: Int,
    val entryPrice: BigDecimal,
    var currentPrice: BigDecimal
) {
    val marketValue: BigDecimal
        get() = currentPrice.multiply(BigDecimal.valueOf(quantity.toLong()))

    val unrealizedPnl: BigDecimal
        get() = currentPrice.subtract(entryPrice).multiply(BigDecimal.valueOf(quantity.toLong()))
}

class PaperBroker(private val startingCash: BigDecimal = BigDecimal("100000")) {
    var cash: BigDecimal = startingCash
        private set
    val positions: MutableMap<String, PaperPosition> = mutableMapOf()
    var realizedPnl: BigDecimal = BigDecimal.ZERO
        private set

    init {
        require(startingCash.signum() >= 0) { "starting cash cannot be negative" }
    }

    fun buy(symbol: String, quantity: Int, price: BigDecimal) {
        validate(symbol, quantity, price)
        val position = positions[symbol]
        if (position != null && position.quantity < 0) {
            throw IllegalArgumentException("position is short")
        }
        val cost = price.multiply(BigDecimal.valueOf(quantity.toLong()))
        if (cost > cash) {
            throw IllegalArgumentException("insufficient paper cash")
        }
        if (position == null) {
            positions[symbol] = PaperPosition(symbol, quantity, price, price)
        } else {
            val totalQuantity = position.quantity + quantity
            val totalCost = position.entryPrice.multiply(BigDecimal.valueOf(position.quantity.toLong())).add(cost)
            positions[symbol] = PaperPosition(
                symbol,
                totalQuantity,
                totalCost.divide(BigDecimal.valueOf(totalQuantity.toLong()), 10, RoundingMode.HALF_UP),
                price
            )
        }
        cash = cash.subtract(cost)
    }

    fun sell(symbol: String, quantity: Int, price: BigDecimal) {
        validate(symbol, quantity, price)
        val position = positions[symbol] ?: throw IllegalArgumentException("cannot sell more than the paper position")
        if (position.quantity <= 0 || quantity > position.quantity) {
            throw IllegalArgumentException("cannot sell more than the paper position")
        }
        realizedPnl = realizedPnl.add(
            price.subtract(position.entryPrice).multiply(BigDecimal.valueOf(quantity.toLong()))
        )
        cash = cash.add(price.multiply(BigDecimal.valueOf(quantity.toLong())))
        val remaining = position.quantity - quantity
        if (remaining == 0) {
            positions.remove(symbol)
        } else {
            positions[symbol] = PaperPosition(symbol, remaining, position.entryPrice, price)
        }
    }

    fun sellShort(symbol: String, quantity: Int, price: BigDecimal) {
        validate(symbol, quantity, price)
        val position = positions[symbol]
        if (position != null && position.quantity > 0) {
            throw IllegalArgumentException("position is long")
        }
        if (position == null) {
            positions[symbol] = PaperPosition(symbol, -quantity, price, price)
        } else {
            val totalQuantity = Math.abs(position.quantity) + quantity
            val totalProceeds = position.entryPrice.multiply(BigDecimal.valueOf(Math.abs(position.quantity).toLong()))
                .add(price.multiply(BigDecimal.valueOf(quantity.toLong())))
            positions[symbol] = PaperPosition(
                symbol,
                -totalQuantity,
                totalProceeds.divide(BigDecimal.valueOf(totalQuantity.toLong()), 10, RoundingMode.HALF_UP),
                price
            )
        }
        cash = cash.add(price.multiply(BigDecimal.valueOf(quantity.toLong())))
    }

    fun buyToCover(symbol: String, quantity: Int, price: BigDecimal) {
        validate(symbol, quantity, price)
        val position = positions[symbol] ?: throw IllegalArgumentException("cannot cover more than the paper short position")
        if (position.quantity >= 0 || quantity > -position.quantity) {
            throw IllegalArgumentException("cannot cover more than the paper short position")
        }
        realizedPnl = realizedPnl.add(
            position.entryPrice.subtract(price).multiply(BigDecimal.valueOf(quantity.toLong()))
        )
        cash = cash.subtract(price.multiply(BigDecimal.valueOf(quantity.toLong())))
        val remaining = position.quantity + quantity
        if (remaining == 0) {
            positions.remove(symbol)
        } else {
            positions[symbol] = PaperPosition(symbol, remaining, position.entryPrice, price)
        }
    }

    fun mark(symbol: String, price: BigDecimal) {
        require(symbol.isNotBlank()) { "symbol is required" }
        require(price.signum() > 0) { "price must be positive" }
        val position = positions[symbol] ?: throw IllegalArgumentException("unknown paper position")
        position.currentPrice = price
    }

    fun snapshot(): Map<String, Any> {
        var marketValue = BigDecimal.ZERO
        var unrealizedPnl = BigDecimal.ZERO
        for (position in positions.values) {
            marketValue = marketValue.add(position.marketValue)
            unrealizedPnl = unrealizedPnl.add(position.unrealizedPnl)
        }
        val positionList = positions.values.map { position ->
            mapOf<String, Any>(
                "symbol" to position.symbol,
                "quantity" to position.quantity,
                "entry_price" to position.entryPrice,
                "current_price" to position.currentPrice,
                "market_value" to position.marketValue,
                "unrealized_pnl" to position.unrealizedPnl
            )
        }
        return mapOf(
            "starting_cash" to startingCash,
            "cash" to cash,
            "equity" to cash.add(marketValue),
            "realized_pnl" to realizedPnl,
            "unrealized_pnl" to unrealizedPnl,
            "positions" to positionList
        )
    }

    private fun validate(symbol: String, quantity: Int, price: BigDecimal) {
        require(symbol.isNotBlank()) { "symbol is required" }
        require(quantity > 0) { "quantity must be a positive integer" }
        require(price.signum() > 0) { "price must be positive" }
    }
}
