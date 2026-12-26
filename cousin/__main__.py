"""Opens both doors of this home: python -m cousin"""
import asyncio
import os

import uvicorn

from . import web


async def main():
    ports = {web.public: int(os.environ.get("PORT", 8080)), web.family: int(os.environ.get("FAMILY_PORT", 8081))}
    await asyncio.gather(*(uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=port, log_level="warning")).serve() for app, port in ports.items()))


asyncio.run(main())
