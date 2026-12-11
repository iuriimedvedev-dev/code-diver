# Code Diver v1.0.0 — Pure Rust Standalone Engine

Высокопроизводительный поисковый движок и MCP-сервер по кодовой базе в виде **единого Rust-бинарника `code-diver` (`v1.0.0 GA`)**. Работает автономно без рантайма Python, Node или Docker для локального CLI и MCP, сочетая гибридный поиск (BM25 + Dense Vectors + Graph Adjacency), двухпроходное кросс-энкодерное переранжирование (Cross-Encoder) и финальный Stage-4 LightGBM Meta-Ranker.

---

## Установка (`v1.0.0`)

### 1. Установка готового релиза (`install.sh`)

Установщик по умолчанию скачивает `v1.0.0`, проверяет SHA-256, извлекает `code-diver` в `~/.local/bin` и fail-soft устанавливает бандлированные веса мета-ранкера `ce_meta_ranker.lgb.txt` (в `~/Library/Application Support/code-diver/models/` на macOS или `${XDG_DATA_HOME:-~/.local/share}/code-diver/models/` на Linux):

```sh
curl -fsSL https://raw.githubusercontent.com/iuriimedvedev-dev/code-diver/HEAD/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
code-diver doctor --json
```

Для headless / CI-окружений пропустите интерактивный `setup`:

```sh
CODE_DIVER_SKIP_SETUP=1 curl -fsSL https://raw.githubusercontent.com/iuriimedvedev-dev/code-diver/HEAD/install.sh | sh
```

### 2. Сборка из исходников

```sh
cargo build --release --bin code-diver --manifest-path native/code_diver_search_bin/Cargo.toml
```

---

## Подкоманды CLI (`code-diver` v1.0.0 — 16 подкоманд)

- **Настройка, рантайм и диагностика:** `setup`, `daemon`, `update-index`, `config`, `doctor`, `info`
- **Индексация и поиск:** `index`, `catalog-compare`, `search` (с поддержкой `--path-prefix <dir>`), `grep` (параллельный поиск на базе ripgrep-крейтов `grep-regex`, `grep-searcher`, `ignore::WalkParallel`), `read`, `tree`, `symbols`
- **Локальный MCP:** `mcp` (stdio), `serve` (общий процесс на Unix-сокете), `shim` (stateless stdio-форвардер к `serve`)

---

## Архитектура, сервисы и веса Stage-4 Meta-Ranker

Движок `code-diver` работает как легковесный нативный клиент к локальным сервисам (их также можно поднимать через `code-diver daemon` для embedder + reranker на `llama-server`):

```text
                      ┌─────────────────────────────────────────┐
                      │         code-diver v1.0.0 (Rust)        │
                      │  - BM25 Inverted Index                  │
                      │  - Graph Fan-in / Adjacency             │
                      │  - Hybrid Fusion (0.42/0.26/0.12/0.10)  │
                      │  - 2-Pass CE Rerank + Path Prefix Filter│
                      │  - LightGBM Meta-Ranker (200 trees,     │
                      │    15 leaves, 16 features)              │
                      └────┬──────────────┬───────────────┬─────┘
                           │              │               │
        Dense Search       │              │ Vector Embed  │ CE Rerank
        :6333              │              │ :8001         │ :18081
       ┌───────────────────▼┐      ┌──────▼──────┐ ┌──────▼────────┐
       │   Qdrant Vector    │      │ vLLM-Metal  │ │  llama-server │
       │       Store        │      │ Qwen3-0.6B  │ │  Qwen3-0.6B   │
       │                    │      │  Embedding  │ │   Reranker    │
       └────────────────────┘      └─────────────┘ └───────────────┘
```

1. **Qdrant** (`http://127.0.0.1:6333`): векторный индекс коллекции.
2. **Embedding Model** (`http://127.0.0.1:8001`): `mlx-community/Qwen3-Embedding-0.6B-4bit-DWQ` (vLLM-Metal pooling или `llama-server` через `code-diver daemon`).
3. **Cross-Encoder Reranker** (`http://127.0.0.1:18081`): `Qwen3-Reranker-0.6B-Q4_K_M.gguf` (`llama-server --embedding --reranking --pooling rank`).
4. **Закоммиченные веса Stage-4 Meta-Ranker**:
   - Отслеживаются в репозитории в [`artifacts/ce_meta_ranker/`](../../artifacts/ce_meta_ranker/README.md): `ce_meta_ranker.lgb.txt` (353 KB, 200 деревьев, 15 листьев, 16 признаков), `ranker.json` и `README.md`.
   - Поставляются в архивах GitHub Releases `v1.0.0` и отдельным релизным ассетом, а также автоматически устанавливаются скриптом `install.sh`.
   - Обучены на связке `mlx-community/Qwen3-Embedding-0.6B-4bit-DWQ` + `Qwen3-Reranker-0.6B-Q4_K_M.gguf` (`llama.cpp`).

---

## Основные сценарии использования

### 1. Самопроверка окружения (`doctor`)

```bash
code-diver doctor
code-diver doctor --json
```

Вывод при штатной работе:
```text
=== code-diver doctor ===
Checking Qdrant (http://localhost:6333)... OK (status 200 OK)
Checking Embedding Service (http://localhost:8001/v1/models)... OK (status 200 OK)
Checking CE Rerank Service (http://localhost:18081/health)... OK (status 200 OK)

Checking local artifacts:
  Catalog: Some("artifacts/rust_catalog.jsonl")
  Graph:   Some("artifacts/rust_graph.jsonl")
  Model:   Some("artifacts/ce_meta_ranker/ce_meta_ranker.lgb.txt")
=========================
```

### 2. Поиск (`search`, `--path-prefix`, REPL, JSON-lines)

```bash
# Одиночный запрос через CLI
code-diver search \
  --catalog artifacts/rust_catalog.jsonl \
  --graph artifacts/rust_graph.jsonl \
  --model artifacts/ce_meta_ranker/ce_meta_ranker.lgb.txt \
  "where is project structure dialog" \
  --limit 10

# Поиск, ограниченный поддиректорией (--path-prefix, аналог MCP path_prefix)
code-diver search \
  --path-prefix platform/lang-impl \
  "rename refactoring processor"

# Быстрый точный/regex-поиск по исходникам (ripgrep-крейты: grep-regex, grep-searcher, ignore::WalkParallel)
code-diver grep "RenameProcessor" --path platform/lang-impl

# Интерактивный режим (REPL; Ctrl+D для выхода)
code-diver search \
  --catalog artifacts/rust_catalog.jsonl \
  --graph artifacts/rust_graph.jsonl \
  --model artifacts/ce_meta_ranker/ce_meta_ranker.lgb.txt

# Потоковый режим JSON Lines (stdin/stdout) для скриптов и бенчмарков
code-diver search --server
```

Формат входного запроса в `--server` (одна строка JSON):
```json
{"query": "where is project structure dialog", "limit": 10}
```

Формат ответа:
```json
{
  "query": "where is project structure dialog",
  "num_results": 10,
  "results": [
    {
      "item_id": "0fc81165-b246-5d8e-b4db-49a6e38cdd84",
      "path": "platform/lang-impl/src/com/intellij/conversion/impl/ui/ConvertProjectDialog.java",
      "score": 0.99396,
      "ce_score": 0.99396,
      "meta_score": -0.08342
    }
  ],
  "timings": {
    "total_ms": 1420.5,
    "embed_ms": 12.4,
    "vector_search_ms": 78.1,
    "bm25_ms": 160.2,
    "ce_first_pass_ms": 1150.3
  }
}
```

### 3. MCP-сервер (`mcp`, `serve` и `shim`)

Бинарник `code-diver` предоставляет **5 read-only MCP-инструментов** (`code_diver_search` с параметрами `query`, `limit`, `preview_chars`, `path_prefix`; `code_diver_read`; `code_diver_symbols`; `code_diver_tree`; `code_diver_info`). Инструмент `code_diver_grep` намеренно убран из MCP (агенты используют встроенный `grep`/ripgrep хоста; CLI-подкоманда `code-diver grep` сохранена). Ответ `initialize` возвращает `instructions`, а каждый инструмент объявляет MCP `annotations` и явные лимиты в схеме.

```sh
# Односессионный stdio MCP
code-diver mcp --root /path/to/repo

# Общий долгоживущий процесс на Unix-сокете + stateless stdio-клиент (Unix)
code-diver serve --listen unix:/tmp/code-diver.sock --root /path/to/repo
code-diver shim --socket /tmp/code-diver.sock
```

Подробнее см. [`docs/integrations/mcp_server.md`](../integrations/mcp_server.md).

### 4. Индексация и инкрементальное обновление

```bash
# Построение локального каталога (превью по умолчанию)
code-diver index

# Атомарная загрузка и проверка общего индекса команды
code-diver update-index

# Инкрементальный diff каталога против коллекции Qdrant (dry-run)
code-diver search --index-update --catalog artifacts/rust_catalog.jsonl

# Применение изменений (эмбеддинг и upsert только измененных файлов + удаление устаревших)
code-diver search --index-update --apply --catalog artifacts/rust_catalog.jsonl
```

---

## Сравнение качества: Code-Diver против Cloud Baseline (Bi-Encoder)

Тестирование на монорепозитории `intellij-community` (135 404 файла, коммит `c6143439a2a4`):

| Метрика | **`code-diver` (Rust Meta-Ranker)** | **`Cloud Baseline (Bi-Encoder)`** | Преимущество |
| :--- | :---: | :---: | :---: |
| **`file_hit_rate@1`** | **0.346** | 0.179 | **+16.7 pp (в 1.93 раза выше)** |
| **`file_hit_rate@3`** | **0.692** | 0.410 | **+28.2 pp (в 1.69 раза выше)** |
| **`file_hit_rate@5`** | **0.782** | 0.564 | **+21.8 pp** |
| **`file_hit_rate@10`** | **0.833** | 0.782 | **+5.1 pp** |
| **`file_mrr@10`** | **0.523** | 0.347 | **+17.6 pp** |
| **`map@10`** | **0.484** | 0.327 | **+15.7 pp** |
| **`ndcg@10`** | **0.567** | 0.434 | **+13.3 pp** |

---

## Запуск фоновых бэкендов вручную на Apple Silicon (Metal)

*(Вместо ручного запуска embedder/reranker можно использовать встроенный супервизор `code-diver daemon`.)*

### 1. Qdrant (Docker)
```bash
docker run -d --name qdrant -p 6333:6333 -v ~/.qdrant_storage:/qdrant/storage qdrant/qdrant
```

### 2. Embedding модель (vLLM-Metal)
```bash
vllm serve mlx-community/Qwen3-Embedding-0.6B-4bit-DWQ \
  --runner pooling \
  --host 127.0.0.1 \
  --port 8001 \
  --max-model-len 512
```

### 3. Cross-Encoder Reranker (llama-server)
```bash
llama-server \
  -m Qwen3-Reranker-0.6B-Q4_K_M.gguf \
  --host 127.0.0.1 \
  --port 18081 \
  --ctx-size 40960 \
  --batch-size 2048 \
  --ubatch-size 2048 \
  --pooling rank \
  --reranking
```
