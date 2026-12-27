import argparse
import json
import time
from decimal import Decimal
from pathlib import Path

from strategy_bot.angel_one import AngelOneClient
from strategy_bot.config import BotConfig
from strategy_bot.dashboard import Dashboard
from strategy_bot.runner import PaperRun, TradingRunner
from strategy_bot.session import SessionManager, SessionStore


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(prog="strategy-bot")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("demo")
    subparsers.add_parser("serve")
    args = parser.parse_args(argv)
    config = BotConfig.from_env()

    if args.command == "demo":
        runs = [
            PaperRun(
                candidate_id="DEMO-CE-1",
                symbol="DEMO-NIFTY-CE",
                side="short",
                quantity=1,
                entry_price=Decimal("100"),
                exit_price=Decimal("90"),
                costs=Decimal("5"),
                capital_required=Decimal("10000"),
                liquidity_score=Decimal("0.9"),
            ),
            PaperRun(
                candidate_id="DEMO-CE-2",
                symbol="DEMO-BANKNIFTY-CE",
                side="long",
                quantity=1,
                entry_price=Decimal("80"),
                exit_price=Decimal("95"),
                costs=Decimal("5"),
                capital_required=Decimal("8000"),
                liquidity_score=Decimal("0.8"),
            ),
        ]
        with TradingRunner(
            max_concurrent_runs=config.max_concurrent_runs,
            max_queue_size=config.max_queue_size,
            starting_cash=config.starting_cash,
        ) as runner:
            results = runner.run_batch(runs)
        print(json.dumps([result.to_dict() for result in results], indent=2))
        return

    client = AngelOneClient(
        api_key=config.angel_one_api_key,
        client_code=config.angel_one_client_code,
        refresh_token=config.angel_one_refresh_token,
    )
    manager = SessionManager(
        client,
        SessionStore(Path.home() / ".strategy_bot" / "session.json"),
        config,
    )
    dashboard = Dashboard(
        manager,
        host=config.dashboard_host,
        port=config.dashboard_port,
    ).start()
    print(f"Dashboard: {dashboard.url}")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        dashboard.stop()


if __name__ == "__main__":
    main()
