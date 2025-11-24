import asyncio
import logging

import aiofiles  # type: ignore
import configargparse  # type: ignore
from tkinter import messagebox
import gui
from utilities import open_async_connection, add_timestamp
from authorize import authorize, InvalidHash

logger = logging.getLogger("gui")
watchdog_logger = logging.getLogger("watchdog")

TIMEOUT = 5


async def watch_for_connection(queue: asyncio.Queue):
    while True:
        try:
            async with asyncio.timeout(TIMEOUT):
                message = await queue.get()
                watchdog_logger.info(message)
        except asyncio.TimeoutError:
            watchdog_logger.info(f"{TIMEOUT}s timeout is elapsed")
            raise ConnectionError("Connection is not alive")


async def send_messages(
    queue: asyncio.Queue,
    status_queue: asyncio.Queue,
    watchdog_queue: asyncio.Queue,
    host: str,
    port: int,
):
    status_queue.put_nowait(gui.SendingConnectionStateChanged.INITIATED)
    async with open_async_connection(host, port) as (reader, writer):
        status_queue.put_nowait(gui.SendingConnectionStateChanged.ESTABLISHED)
        watchdog_queue.put_nowait("Connection is alive. Prompt before auth")
        info = await authorize(reader, writer, args.token)
        watchdog_queue.put_nowait("Connection is alive. Authorization done")
        event = gui.NicknameReceived(info["nickname"])
        status_queue.put_nowait(event)
        while True:
            message = await queue.get()
            encoded_message = message.strip().replace("\n", "").encode() + b"\n\n"
            writer.write(encoded_message)
            await writer.drain()
            watchdog_queue.put_nowait("Connection is alive. Message sent")


async def read_messages(
    queue: asyncio.Queue,
    status_queue: asyncio.Queue,
    log_queue: asyncio.Queue,
    watchdog_queue: asyncio.Queue,
    host: str,
    port: int,
):
    status_queue.put_nowait(gui.ReadConnectionStateChanged.INITIATED)
    async with open_async_connection(host, port) as (reader, writer):
        status_queue.put_nowait(gui.ReadConnectionStateChanged.ESTABLISHED)
        while True:
            data = await reader.readuntil(separator=b"\n")
            watchdog_queue.put_nowait("Connection is alive. New message in chat")
            data_with_timestamp = add_timestamp(data.decode())
            queue.put_nowait(data_with_timestamp)
            log_queue.put_nowait(data_with_timestamp)


async def log_messages(filepath: str, queue: asyncio.Queue):
    async with aiofiles.open(f"{filepath}", mode="a") as f:
        while True:
            message_with_timestamp = await queue.get()
            await f.write(message_with_timestamp)


def load_messages(filepath: str, queue: asyncio.Queue):
    with open(filepath, "r") as f:
        for line in f:
            queue.put_nowait(line)


async def main():
    messages_queue = asyncio.Queue()
    sending_queue = asyncio.Queue()
    status_updates_queue = asyncio.Queue()
    log_queue = asyncio.Queue()
    watchdog_queue = asyncio.Queue()

    load_messages(args.logfile, messages_queue)
    try:
        await asyncio.gather(
            send_messages(
                sending_queue,
                status_updates_queue,
                watchdog_queue,
                args.host,
                args.write_port,
            ),
            read_messages(
                messages_queue,
                status_updates_queue,
                log_queue,
                watchdog_queue,
                args.host,
                args.read_port,
            ),
            log_messages(args.logfile, log_queue),
            watch_for_connection(watchdog_queue),
            gui.draw(messages_queue, sending_queue, status_updates_queue),
        )
    except InvalidHash as e:
        logger.error(e)
        messagebox.showerror("Ошибка", "Неверный токен")


if __name__ == "__main__":
    handler = logging.StreamHandler()
    formater = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    handler.setFormatter(formater)
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)
    watchdog_logger.addHandler(handler)
    watchdog_logger.setLevel(logging.INFO)

    parser = configargparse.ArgParser(default_config_files=[".env"])
    parser.add("--host", default="minechat.dvmn.org", help="Хост")
    parser.add("--read_port", default=5000, help="Порт для чтения сообщений")
    parser.add(
        "--logfile", default="chat_log.txt", help="Файл для логирования сообщений"
    )
    parser.add("--write_port", default=5050, help="Порт для отправки сообщений")
    parser.add(
        "--token",
        default=None,
        help="Токен пользователя. Если не указан ищем в --hash_filename",
    )
    parser.add("--nickname", default=None, help="Имя пользователя для регистрации")
    parser.add(
        "--hash_filename", default="local_account.txt", help="Файл для хранения хеша"
    )
    args = parser.parse_args()

    asyncio.run(main())
