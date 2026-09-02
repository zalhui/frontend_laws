# NPA Compare Assistant MVP

MVP AI-ассистента для сравнения редакций нормативных правовых актов. Система принимает две версии документа, строит diff, ищет релевантные нормы закона и определяет уровень риска по каждому изменению.

## Стек

- Frontend: Next.js + TypeScript + Tailwind CSS
- Backend: FastAPI + SQLite
- AI: OpenAI API с резервным эвристическим режимом без ключа
- Embeddings: `sentence-transformers` с fallback на hashing embeddings
- Vector search: FAISS с fallback на numpy similarity

## Что умеет MVP

- загрузка двух файлов (`.pdf` и `.docx`)
- асинхронный запуск анализа в фоне
- разбиение документа на пункты
- поиск отличий между редакциями
- retrieval по mock-базе законов
- AI/эвристический анализ конфликтов и уровня риска
- UI для просмотра diff, риска и объяснений

## Структура проекта

```text
backend/
  main.py
  api/
  services/
  models/
  database/
  data/mock_laws.json
frontend/
  pages/
  components/
  lib/
examples/
  old_regulation.txt
  new_regulation.txt
```

## Быстрый старт

### 1. Подготовить переменные окружения

```bash
cp .env.example .env
```

Если хотите использовать OpenAI API, заполните `OPENAI_API_KEY`. Без ключа backend тоже работает и использует эвристический fallback.

### 2. Запустить backend

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload
```

Backend поднимется на `http://127.0.0.1:8000`.

Чтобы включить полноценные semantic embeddings и FAISS retrieval:

```bash
pip install -r backend/requirements-ai.txt
```

### 3. Запустить frontend

Во втором терминале:

```bash
cd frontend
npm install
npm run dev
```

Frontend будет доступен на `http://127.0.0.1:3000`.

## API

### `POST /documents/upload`

Принимает файл `multipart/form-data` и возвращает:

```json
{
  "document_id": "uuid",
  "filename": "example.docx"
}
```

### `POST /analysis/compare`

Тело запроса:

```json
{
  "old_document_id": "uuid",
  "new_document_id": "uuid"
}
```

Ответ:

```json
{
  "analysis_id": "uuid",
  "status": "queued"
}
```

### `GET /analysis/{id}`

Возвращает статус анализа и список изменений:

```json
{
  "id": "uuid",
  "status": "completed",
  "changes": [
    {
      "old": "Обращения граждан рассматриваются в срок до 30 дней",
      "new": "Обращения граждан рассматриваются в срок до 45 дней",
      "risk": "red",
      "law": "59-ФЗ, Статья 12",
      "explanation": "Срок превышает установленный законом предел",
      "conflict": true
    }
  ]
}
```

## Как работает pipeline

1. `parser_service.py` читает `pdf/docx`
2. текст разбивается на пункты регулярными выражениями
3. `diff_service.py` ищет изменения через `difflib`
4. semantic similarity считает близость старой и новой формулировки
5. `retrieval_service.py` ищет релевантные статьи закона через FAISS
6. `llm_service.py` запрашивает OpenAI или использует fallback-анализ
7. `analysis_service.py` сохраняет результат в SQLite

## Mock база законов

Файл [`backend/data/mock_laws.json`](/mnt/data/hackathon/backend/data/mock_laws.json) содержит несколько статей:

- 59-ФЗ о сроках рассмотрения обращений
- 152-ФЗ о персональных данных
- 63-ФЗ об электронной подписи
- 149-ФЗ о защите информации

## Демоданные

В каталоге [`examples/old_regulation.txt`](/mnt/data/hackathon/examples/old_regulation.txt) и [`examples/new_regulation.txt`](/mnt/data/hackathon/examples/new_regulation.txt) лежат тексты старой и новой редакций.

Для загрузки через UI нужны `.pdf` или `.docx`. Ниже скрипт, который создаёт demo `.docx` из этих текстов:

```bash
python scripts/create_demo_docx.py
```

После этого можно загрузить:

- `examples/old_regulation.docx`
- `examples/new_regulation.docx`

## Полезные детали

- SQLite-файл создаётся автоматически: [`backend/database/app.db`](/mnt/data/hackathon/backend/database/app.db)
- Загруженные файлы складываются в [`backend/storage/uploads`](/mnt/data/hackathon/backend/storage/uploads)
- При первом запуске `sentence-transformers` может скачать модель `paraphrase-multilingual-MiniLM-L12-v2`
- Если `faiss` или модель эмбеддингов недоступны, приложение не падает и использует fallback-режим
- `backend/requirements.txt` достаточно для базового локального запуска, а `backend/requirements-ai.txt` включает более тяжёлые AI-зависимости

## Ограничения MVP

- mock retrieval-база небольшая и хранится в JSON
- фоновые задачи выполняются внутри процесса FastAPI
- юридический анализ носит ассистивный характер и не заменяет финальную экспертную проверку
