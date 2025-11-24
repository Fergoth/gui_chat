import asyncio
import logging
import socket
from tkinter import messagebox

import aiofiles  # type: ignore
import configargparse  # type: ignore
from anyio import create_task_group

import gui
from authorize import InvalidHash, authorize
from utilities import add_timestamp, open_async_connection, load_hash_from_file

logger = logging.getLogger("gui")
watchdog_logger = logging.getLogger("watchdog")

TIMEOUT = 5
TIMEOUT_FOR_RECONECT = 2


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
    queues: dict[str, asyncio.Queue],
    host: str,
    port: int,
):
    status_queue, watchdog_queue, sending_queue = (
        queues["status_updates_queue"],
        queues["watchdog_queue"],
        queues["sending_queue"],
    )
    status_queue.put_nowait(gui.SendingConnectionStateChanged.INITIATED)
    try:
        async with open_async_connection(host, port) as (reader, writer):
            status_queue.put_nowait(gui.SendingConnectionStateChanged.ESTABLISHED)
            watchdog_queue.put_nowait("Connection is alive. Prompt before auth")
            if args.token is not None:
                token = args.token
            else:
                try:
                    args.token = token = load_hash_from_file(args.hash_filename)
                except FileNotFoundError:
                    raise InvalidHash("Hash file not found")
            info = await authorize(reader, writer, token)
            watchdog_queue.put_nowait("Connection is alive. Authorization done")
            event = gui.NicknameReceived(info["nickname"])
            status_queue.put_nowait(event)
            while True:
                message = await sending_queue.get()
                encoded_message = message.strip().replace("\n", "").encode() + b"\n\n"
                writer.write(encoded_message)
                await writer.drain()
                watchdog_queue.put_nowait("Connection is alive. Message sent")
    finally:
        status_queue.put_nowait(gui.SendingConnectionStateChanged.CLOSED)


async def read_messages(
    queues: dict[str, asyncio.Queue],
    host: str,
    port: int,
):
    status_queue, watchdog_queue, queue, log_queue = (
        queues["status_updates_queue"],
        queues["watchdog_queue"],
        queues["messages_queue"],
        queues["log_queue"],
    )
    status_queue.put_nowait(gui.ReadConnectionStateChanged.INITIATED)
    try:
        async with open_async_connection(host, port) as (reader, writer):
            status_queue.put_nowait(gui.ReadConnectionStateChanged.ESTABLISHED)
            while True:
                data = await reader.readuntil(separator=b"\n")
                watchdog_queue.put_nowait("Connection is alive. New message in chat")
                data_with_timestamp = add_timestamp(data.decode())
                queue.put_nowait(data_with_timestamp)
                log_queue.put_nowait(data_with_timestamp)
    finally:
        status_queue.put_nowait(gui.ReadConnectionStateChanged.CLOSED)


async def log_messages(filepath: str, queue: asyncio.Queue):
    async with aiofiles.open(f"{filepath}", mode="a") as f:
        while True:
            message_with_timestamp = await queue.get()
            await f.write(message_with_timestamp)


def load_messages_from_file(filepath: str, queue: asyncio.Queue):
    with open(filepath, "r") as f:
        for line in f:
            queue.put_nowait(line)


async def handle_connection(queues: dict[str, asyncio.Queue]):
    while True:
        try:
            async with create_task_group() as tg:
                tg.start_soon(watch_for_connection, queues["watchdog_queue"])
                tg.start_soon(
                    send_messages,
                    queues,
                    args.host,
                    args.write_port,
                )
                tg.start_soon(
                    read_messages,
                    queues,
                    args.host,
                    args.read_port,
                )
        except* (ConnectionError, socket.gaierror) as eg:
            await asyncio.sleep(TIMEOUT_FOR_RECONECT)
            for e in eg.exceptions:
                queues["watchdog_queue"].put_nowait(e)


async def main():
    sending_queue = asyncio.Queue()
    status_updates_queue = asyncio.Queue()
    log_queue = asyncio.Queue()
    watchdog_queue = asyncio.Queue()
    messages_queue = asyncio.Queue()
    queues = {
        "sending_queue": sending_queue,
        "status_updates_queue": status_updates_queue,
        "log_queue": log_queue,
        "watchdog_queue": watchdog_queue,
        "messages_queue": messages_queue,
    }
    load_messages_from_file(args.logfile, messages_queue)
    try:
        async with create_task_group() as tg:
            tg.start_soon(handle_connection, queues)
            tg.start_soon(log_messages, args.logfile, log_queue)
            tg.start_soon(gui.draw, messages_queue, sending_queue, status_updates_queue)
    except* InvalidHash as e:
        logger.error(e)
        messagebox.showerror("Ошибка", "Неверный токен")
    except* gui.TkAppClosed:
        logger.info("Выход из программы")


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
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Выход из программы")
