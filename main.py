import asyncio
import time

import configargparse  # type: ignore

import gui


async def main():
    messages_queue = asyncio.Queue()
    sending_queue = asyncio.Queue()
    status_updates_queue = asyncio.Queue()

    await asyncio.gather(
        generate_messages(messages_queue),
        gui.draw(messages_queue, sending_queue, status_updates_queue),
    )


async def generate_messages(queue):
    while True:
        await asyncio.sleep(1)
        queue.put_nowait(f"time: {time.time()}")


if __name__ == "__main__":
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
