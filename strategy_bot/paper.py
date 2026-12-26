from dataclasses import dataclass
from decimal import Decimal


@dataclass
class PaperPosition:
    symbol: str
    quantity: int
    entry_price: Decimal
    current_price: Decimal

    @property
    def market_value(self) -> Decimal:
        return self.current_price * self.quantity

    @property
    def unrealized_pnl(self) -> Decimal:
        return (self.current_price - self.entry_price) * self.quantity


class PaperBroker:
    def __init__(self, starting_cash: Decimal = Decimal("100000")):
        starting_cash = Decimal(starting_cash)
        if starting_cash < 0:
            raise ValueError("starting cash cannot be negative")
        self.starting_cash = starting_cash
        self.cash = starting_cash
        self.positions: dict[str, PaperPosition] = {}
        self.realized_pnl = Decimal("0")

    def buy(self, symbol: str, quantity: int, price: Decimal) -> None:
        symbol = self._validate_symbol(symbol)
        quantity = self._validate_quantity(quantity)
        price = self._validate_price(price)
        position = self.positions.get(symbol)
        if position is not None and position.quantity < 0:
            raise ValueError("position is short")
        cost = price * quantity
        if cost > self.cash:
            raise ValueError("insufficient paper cash")
        if position is None:
            self.positions[symbol] = PaperPosition(symbol, quantity, price, price)
        else:
            total_quantity = position.quantity + quantity
            total_cost = position.entry_price * position.quantity + cost
            self.positions[symbol] = PaperPosition(
                symbol,
                total_quantity,
                total_cost / total_quantity,
                price,
            )
        self.cash -= cost

    def sell(self, symbol: str, quantity: int, price: Decimal) -> None:
        symbol = self._validate_symbol(symbol)
        quantity = self._validate_quantity(quantity)
        price = self._validate_price(price)
        position = self.positions.get(symbol)
        if position is None or position.quantity <= 0 or quantity > position.quantity:
            raise ValueError("cannot sell more than the paper position")
        self.realized_pnl += (price - position.entry_price) * quantity
        self.cash += price * quantity
        remaining = position.quantity - quantity
        if remaining == 0:
            del self.positions[symbol]
        else:
            self.positions[symbol] = PaperPosition(
                symbol,
                remaining,
                position.entry_price,
                price,
            )

    def sell_short(self, symbol: str, quantity: int, price: Decimal) -> None:
        symbol = self._validate_symbol(symbol)
        quantity = self._validate_quantity(quantity)
        price = self._validate_price(price)
        position = self.positions.get(symbol)
        if position is not None and position.quantity > 0:
            raise ValueError("position is long")
        if position is None:
            self.positions[symbol] = PaperPosition(symbol, -quantity, price, price)
        else:
            total_quantity = abs(position.quantity) + quantity
            total_proceeds = position.entry_price * abs(position.quantity) + price * quantity
            self.positions[symbol] = PaperPosition(
                symbol,
                -total_quantity,
                total_proceeds / total_quantity,
                price,
            )
        self.cash += price * quantity

    def buy_to_cover(self, symbol: str, quantity: int, price: Decimal) -> None:
        symbol = self._validate_symbol(symbol)
        quantity = self._validate_quantity(quantity)
        price = self._validate_price(price)
        position = self.positions.get(symbol)
        if position is None or position.quantity >= 0 or quantity > abs(position.quantity):
            raise ValueError("cannot cover more than the paper short position")
        self.realized_pnl += (position.entry_price - price) * quantity
        self.cash -= price * quantity
        remaining = position.quantity + quantity
        if remaining == 0:
            del self.positions[symbol]
        else:
            self.positions[symbol] = PaperPosition(
                symbol,
                remaining,
                position.entry_price,
                price,
            )

    def mark(self, symbol: str, price: Decimal) -> None:
        symbol = self._validate_symbol(symbol)
        price = self._validate_price(price)
        position = self.positions.get(symbol)
        if position is None:
            raise ValueError("unknown paper position")
        position.current_price = price

    def snapshot(self) -> dict:
        positions = [
            {
                "symbol": position.symbol,
                "quantity": position.quantity,
                "entry_price": position.entry_price,
                "current_price": position.current_price,
                "market_value": position.market_value,
                "unrealized_pnl": position.unrealized_pnl,
            }
            for position in self.positions.values()
        ]
        unrealized_pnl = sum(
            (position.unrealized_pnl for position in self.positions.values()),
            Decimal("0"),
        )
        market_value = sum(
            (position.market_value for position in self.positions.values()),
            Decimal("0"),
        )
        return {
            "starting_cash": self.starting_cash,
            "cash": self.cash,
            "equity": self.cash + market_value,
            "realized_pnl": self.realized_pnl,
            "unrealized_pnl": unrealized_pnl,
            "positions": positions,
        }

    @staticmethod
    def _validate_symbol(symbol: str) -> str:
        if not isinstance(symbol, str) or not symbol.strip():
            raise ValueError("symbol is required")
        return symbol.strip()

    @staticmethod
    def _validate_quantity(quantity: int) -> int:
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
            raise ValueError("quantity must be a positive integer")
        return quantity

    @staticmethod
    def _validate_price(price: Decimal) -> Decimal:
        price = Decimal(price)
        if price <= 0:
            raise ValueError("price must be positive")
        return price
