# meet-to-text

Сервис автоматической транскрибации видео с разбивкой по спикерам (диаризация).

Всё обрабатывается локально — данные не покидают ваш сервер.

## Архитектура

```
Клиент → Nginx → FastAPI → Redis/Celery → Worker (whisperx) → MinIO
```

- **FastAPI** — REST API (загрузка видео, статус, результат)
- **Redis + Celery** — очередь задач и асинхронная обработка
- **Worker** — транскрибация через WhisperX (faster-whisper + pyannote-audio)
- **MinIO** — объектное хранилище для видео и результатов
- **Nginx** — reverse proxy

## Эндпоинты

| Метод | Путь | Описание |
|-------|------|----------|
| POST | `/api/transcribe` | Загрузить видео, запустить транскрибацию |
| GET | `/api/status/{task_id}` | Проверить статус задачи |
| GET | `/api/result/{task_id}` | Получить результат |

## Форматы вывода

- `txt` — чистый текст
- `json` — структурированные данные с таймкодами и спикерами
- `srt` — субтитры
- `vtt` — WebVTT субтитры

## Быстрый запуск

```bash
cp .env.example .env
# отредактируйте .env (HF_TOKEN обязателен для диаризации)
docker compose up -d
```

## Переменные окружения

| Переменная | Описание |
|-----------|----------|
| `REDIS_URL` | URL подключения к Redis |
| `MINIO_ENDPOINT` | Адрес MinIO |
| `MINIO_ACCESS_KEY` | Логин MinIO |
| `MINIO_SECRET_KEY` | Пароль MinIO |
| `MINIO_BUCKET` | Бакет для хранения файлов |
| `WHISPER_MODEL` | Модель WhisX (tiny, base, small, medium, large) |
| `HF_TOKEN` | Токен HuggingFace (для pyannote-audio) |

## Требования к оборудованию

См. [guide-hardware.md](guide-hardware.md).
