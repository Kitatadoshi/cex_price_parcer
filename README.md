# CEX Second-Tick Collector

Асинхронный сборщик тиков с централизованных крипто-бирж (CEX) с агрегацией до секундного таймфрейма. Основан на `ccxt` и поддерживает быстрое переключение между разными способами сохранения данных.

## Возможности

- Поддержка бирж: **MEXC**, **Bybit**, **Bitget**, **CoinEx**, **XT.com**, **BingX**, **Gate.io** (легко расширяется на любые биржи из `ccxt`).
- Агрегация сделок в секундные свечи (last price, volume, trade count).
- Асинхронный опрос API с учётом лимитов `ccxt`.
- Гибкая система хранения: CSV, SQLite, MongoDB, PostgreSQL (легко добавить новые бэкенды).
- Конфигурирование через JSON/YAML файл.

## Установка

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Конфигурация

Пример файла [config.example.yaml](config.example.yaml):

```yaml
poll_interval: 1.0
storage:
  backend: csv
  options:
    directory: ./data
exchanges:
  mexc:
    symbols:
      - BTC/USDT
      - ETH/USDT
  bybit:
    symbols:
      - BTC/USDT
    params:
      options:
        defaultType: swap
  bitget:
    symbols:
      - BTC/USDT
  coinex:
    symbols:
      - BTC/USDT
  xt:
    symbols:
      - BTC/USDT
  bingx:
    symbols:
      - BTC/USDT
  gateio:
    symbols:
      - BTC/USDT
```

### Настройки хранения

- `csv` — пишет отдельный CSV файл для каждой пары (параметр `directory`).
- `sqlite` — база SQLite с таблицей `ticks` (параметр `database`).
- `mongodb` — коллекция MongoDB (параметры `uri`, `database`, `collection`).
- `postgres` — база PostgreSQL (параметры `dsn`, `schema`, `table`).

## Запуск

```bash
python -m cex_price_parser.main config.example.yaml
```

Процесс можно остановить `Ctrl+C`. При завершении данные корректно закрываются/сохраняются.

## Структура проекта

- `cex_price_parser/models.py` — модели данных и агрегация сделок в секунды.
- `cex_price_parser/exchange_client.py` — обёртка над `ccxt` для асинхронного получения сделок.
- `cex_price_parser/collector.py` — диспетчер, который опрашивает биржи и отправляет данные в хранилище.
- `cex_price_parser/storage/` — реализации различных хранилищ.
- `cex_price_parser/main.py` — CLI запуск, чтение конфигурации.

## Расширение

- Добавить новую биржу — просто указать её идентификатор из `ccxt` и список торговых пар в конфиге.
- Добавить новое хранилище — реализовать класс-наследник `BaseStorage` и зарегистрировать его в `StorageConfig`.

## Предупреждения

- Для MongoDB и PostgreSQL требуется запущенная СУБД и корректные параметры подключения.
- Некоторые биржи могут требовать дополнительные параметры (`params`) — см. документацию `ccxt`.
- Тестирование с реальными биржами может потребовать API ключи и соблюдения лимитов.

Удачного трейдинга и аналитики! 🚀
