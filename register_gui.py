import configargparse
import asyncio
import json
import sys
import tkinter as tk
from json import JSONDecodeError
from tkinter import messagebox

import aiofiles
from anyio import create_task_group

from gui import update_tk, TkAppClosed, process_new_message
from utilities import open_async_connection, save_local_hash


async def create_account(nickname: str) -> None:
    host = args.host
    port = args.write_port
    async with open_async_connection(host, port) as (reader, writer):
        reader, writer = await asyncio.open_connection(host, port)
        # Запрос на имя пользователя
        response = await reader.readline()
        # Оставляем пустым чтобы ввести имя пользователя вместо хэша
        writer.write(b"\n")
        await writer.drain()
        response = await reader.readline()
        writer.write(nickname.strip().replace("\n", " ").encode() + b"\n")
        await writer.drain()
        response = await reader.readline()
    save_local_hash(args.hash_filename, json.loads(response)["account_hash"])
    messagebox.showinfo("Регистрация", "Регистрация успешно завершена")


def register(root, nickname):
    asyncio.run(create_account(nickname))
    root.destroy()


if __name__ == "__main__":
    parser = configargparse.ArgParser(default_config_files=[".register_env"])
    parser.add("--host", default="minechat.dvmn.org", help="Хост")
    parser.add("--write_port", default=5050, help="Порт для отправки сообщений")
    parser.add(
        "--hash_filename", default="local_account.txt", help="Файл для хранения хеша"
    )
    args = parser.parse_args()

    root = tk.Tk()
    root.title("Регистрация")
    root.geometry("300x100")
    root.resizable(False, False)
    ent = tk.Entry(root, width=20, font=("Arial", 10))
    btn = tk.Button(root, text="Зарегистрировать", command=lambda: register(root,ent.get()))
    ent.pack()
    btn.pack()
    root.mainloop()
