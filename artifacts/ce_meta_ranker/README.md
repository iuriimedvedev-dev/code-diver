# CE Meta-Ranker (`ce_meta_ranker.lgb.txt`)

Stage-4 LightGBM LambdaRank meta-ranker (H-91a champion, 200 trees, 15 leaves, 16 features).

## Artifacts

| File | Description | SHA-256 |
| --- | --- | --- |
| `ce_meta_ranker.lgb.txt` | LightGBM text booster (353 KB), loaded natively by Rust `code-diver` and Python LightGBM | `8dcadfdc02b050fd35ebafca7f436c822859ff38cfeba4f9bd1203abc90e5010` |
| `ranker.json` | Manifest with feature names, split metrics, and training provenance | — |

## Training Provenance

- **Date / Experiment:** 2026-09-04 (`H-91a`), trained via `scripts/train_ce_meta_ranker.py` (seed 42, 856 train / 209 test queries).
- **Embedder used during training:** `mlx-community/Qwen3-Embedding-0.6B-4bit-DWQ` (1024-dim, MLX backend).
- **Cross-encoder reranker used during training:** `Qwen3-Reranker-0.6B-Q4_K_M.gguf` (`Voodisss/Qwen3-Reranker-0.6B-GGUF-llama_cpp`, `llama.cpp` `llama-server --embedding --reranking --pooling rank`, probability `[0, 1]` scale).
- **Cross-backend note:** The cross-encoder features came from `llama.cpp` GGUF (not MLX CE), while Stage-1 dense retrieval scores came from the MLX 4-bit DWQ embedder. When pairing this model with a GGUF embedder (`Qwen3-Embedding-0.6B-Q8_0.gguf`), validate on your target queries (an observed -4.4 pp shift on hard FileHit@5 occurred when switching embedder from MLX DWQ to GGUF Q8_0 without retraining the meta-ranker).

## Holdout Metrics (209 test queries)

- **NDCG@10:** `0.8108` (base `0.7044`)
- **Recall@10:** `0.8570` (base `0.8206`)
