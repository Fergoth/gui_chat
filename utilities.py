import asyncio
import datetime
from contextlib import asynccontextmanager


@asynccontextmanager
async def open_async_connection(host: str, port: int):
    reader, writer = await asyncio.open_connection(host, port)
    try:
        yield reader, writer
    finally:
        writer.close()
        await writer.wait_closed()


def add_timestamp(message: str):
    return f"[{datetime.datetime.now().strftime('%d.%m.%y %H:%M')}] {message}"
