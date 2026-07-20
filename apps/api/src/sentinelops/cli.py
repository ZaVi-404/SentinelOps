import argparse
import asyncio

from pydantic import SecretStr

from sentinelops.core.config import get_settings
from sentinelops.core.security import seed_demo_users
from sentinelops.infrastructure.db import models  # noqa: F401
from sentinelops.infrastructure.db.database import Database


async def init_demo_users(responder_password: str, approver_password: str) -> None:
    settings = get_settings().model_copy(
        update={
            "demo_responder_password": SecretStr(responder_password),
            "demo_approver_password": SecretStr(approver_password),
        }
    )
    settings.ensure_runtime_directories()
    database = Database(settings.database_url)
    await database.create_schema()
    await seed_demo_users(database, settings)
    await database.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="SentinelOps administration commands")
    subparsers = parser.add_subparsers(dest="command", required=True)
    users = subparsers.add_parser("init-demo-users")
    users.add_argument("--responder-password", required=True)
    users.add_argument("--approver-password", required=True)
    args = parser.parse_args()
    if args.command == "init-demo-users":
        if len(args.responder_password) < 8 or len(args.approver_password) < 8:
            parser.error("demo passwords must contain at least 8 characters")
        asyncio.run(init_demo_users(args.responder_password, args.approver_password))


if __name__ == "__main__":
    main()
