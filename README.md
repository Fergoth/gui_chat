# Асинхронный чат с графическим интерфейсом.
Для отправки сообщений необходим токен. Для зарегистрированных пользователей можно добавить токен в переменную окружения token. Для регистрации запустите скрипт register_gui.py и введите имя пользователя.

## Утилиты
Утилита register_gui.py регистрирует пользователя в чате и сохраняет хеш в файл (по умолчанию local_account.txt)
Утилита main.py Основной графический чат для пользователя, автоматически авторизуется по хэшу из файла local_account.txt или параметров командной строки

## Окружение

## Установка
Для запуска требуется python версии 3.13.6 Или установленная утилита [uv](https://docs.astral.sh/uv/) 

## Установка зависимостей (если нет uv) 
```sh
pip install -r requirements.txt
```
### параметры запуска скрипта main.py
Или .env файл c начинающихся с READ (смотри пример в .env файле)

```
usage: main.py [-h] [--host HOST] [--read_port READ_PORT] [--logfile LOGFILE] [--write_port WRITE_PORT] [--token TOKEN] [--nickname NICKNAME] [--hash_filename HASH_FILENAME]

options:
  -h, --help            show this help message and exit
  --host HOST           Хост
  --read_port READ_PORT
                        Порт для чтения сообщений
  --logfile LOGFILE     Файл для логирования сообщений
  --write_port WRITE_PORT
                        Порт для отправки сообщений
  --token TOKEN         Токен пользователя. Если не указан ищем в --hash_filename
  --nickname NICKNAME   Имя пользователя для регистрации
  --hash_filename HASH_FILENAME
                        Файл для хранения хеша

Args that start with '--' can also be set in a config file (.env). Config file syntax allows: key=value, flag=true, stuff=[a,b,c] (for details, see syntax at https://goo.gl/R74nmi).
In general, command-line values override config file values which override defaults.
```
### Пример запуска скрипта main.py
```sh
python main.py --host minechat.dvmn.org --read_port 5000 --write_port 5050 --logfile yourlog.txt
```
### При наличии uv
- Просто запустите скрипт с помощью uv 
```sh
uv run main.py --host minechat.dvmn.org --port 5000 --logfile yourlog.txt
```

### Использование
Для минимального использования запустите gui скрипт register_gui.py и введите имя пользователя.
После этого локально сохранится хэш пользователя в local_account.txt

После запустите сам чат main.py