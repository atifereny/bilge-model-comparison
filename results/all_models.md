| Sistem | Lisans | R@1 | R@5 | R@10 | MRR | R@1 esnek gold | p50 ms | VRAM GB | R@1 farkı (BGE-M3'e göre; %95 GA; McNemar p; Holm) | R@5 farkı |
|---|---|---|---|---|---|---|---|---|---|---|
| codefuse-ai/F2LLM-v2-4B | Apache-2.0 | 0.506 | 0.810 | 0.892 | 0.637 | 0.595 | 91.7 | 8.3 | +0.057 [-0.006, +0.127]; p=0.136 (Holm 1.000) | +0.095 [+0.038, +0.152]; p=0.003 (Holm 0.049) * |
| jinaai/jina-embeddings-v3-hf | CC-BY-NC-4.0 | 0.494 | 0.715 | 0.823 | 0.602 | 0.614 | 57.0 | 1.3 | +0.044 [-0.032, +0.120]; p=0.324 (Holm 1.000) | +0.000 [-0.057, +0.057]; p=1.000 (Holm 1.000) |
| jinaai/jina-embeddings-v5-text-nano | CC-BY-NC-4.0 | 0.475 | 0.753 | 0.816 | 0.591 | 0.563 | 49.2 | 1.2 | +0.025 [-0.051, +0.101]; p=0.627 (Holm 1.000) | +0.038 [-0.025, +0.101]; p=0.327 (Holm 1.000) |
| Qwen/Qwen3-Embedding-4B | Apache-2.0 | 0.475 | 0.829 | 0.899 | 0.631 | 0.570 | 81.1 | 8.3 | +0.025 [-0.051, +0.108]; p=0.636 (Holm 1.000) | +0.114 [+0.051, +0.177]; p=0.001 (Holm 0.019) * |
| BGE-M3 (dense) | MIT | 0.449 | 0.715 | 0.797 | 0.567 | 0.538 | 18.1 | 1.3 | (referans) | (referans) |
| ytu-ce-cosmos/turkish-e5-large | MIT | 0.437 | 0.778 | 0.867 | 0.587 | 0.532 | 20.4 | 1.3 | -0.013 [-0.076, +0.057]; p=0.856 (Holm 1.000) | +0.063 [+0.013, +0.114]; p=0.031 (Holm 0.556) |
| jinaai/jina-embeddings-v5-text-small | CC-BY-NC-4.0 | 0.418 | 0.684 | 0.804 | 0.540 | 0.506 | 169.8 | 2.3 | -0.032 [-0.101, +0.044]; p=0.500 (Holm 1.000) | -0.032 [-0.108, +0.044]; p=0.500 (Holm 1.000) |
| Snowflake/snowflake-arctic-embed-l-v2.0 | Apache-2.0 | 0.418 | 0.722 | 0.772 | 0.548 | 0.494 | 19.6 | 1.3 | -0.032 [-0.089, +0.032]; p=0.405 (Holm 1.000) | +0.006 [-0.051, +0.063]; p=1.000 (Holm 1.000) |
| Bilge-embedding-1B | bilge-community-1.0 | 0.392 | 0.633 | 0.772 | 0.512 | 0.430 | 23.5 | 3.9 | -0.057 [-0.127, +0.013]; p=0.150 (Holm 1.000) | -0.082 [-0.152, -0.013]; p=0.035 (Holm 0.596) |
| Alibaba-NLP/gte-multilingual-base | Apache-2.0 | 0.392 | 0.684 | 0.778 | 0.513 | 0.456 | 14.1 | 0.8 | -0.057 [-0.133, +0.019]; p=0.188 (Holm 1.000) | -0.032 [-0.101, +0.038]; p=0.473 (Holm 1.000) |
| multilingual-e5-large | MIT | 0.386 | 0.734 | 0.816 | 0.537 | 0.494 | 15.7 | 1.3 | -0.063 [-0.133, +0.006]; p=0.110 (Holm 1.000) | +0.019 [-0.038, +0.076]; p=0.664 (Holm 1.000) |
| google/embeddinggemma-2 | Apache-2.0 | 0.310 | 0.595 | 0.709 | 0.438 | 0.354 | 84.2 | 2.5 | -0.139 [-0.215, -0.063]; p=0.000 (Holm 0.011) * | -0.120 [-0.190, -0.051]; p=0.001 (Holm 0.026) * |
| Qwen3-Embedding-0.6B | Apache-2.0 | 0.297 | 0.544 | 0.658 | 0.419 | 0.348 | 54.1 | 2.6 | -0.152 [-0.234, -0.070]; p=0.001 (Holm 0.012) * | -0.171 [-0.247, -0.095]; p=0.000 (Holm 0.001) * |
| intfloat/multilingual-e5-base | MIT | 0.291 | 0.544 | 0.665 | 0.416 | 0.323 | 10.5 | 0.7 | -0.158 [-0.234, -0.082]; p=0.000 (Holm 0.004) * | -0.171 [-0.247, -0.095]; p=0.000 (Holm 0.001) * |
| BM25 (Snowball kök) | - | 0.272 | 0.468 | 0.576 | 0.366 | 0.323 | 1.3 | - | -0.177 [-0.259, -0.095]; p=0.000 (Holm 0.003) * | -0.247 [-0.329, -0.171]; p=0.000 (Holm 0.000) * |
| intfloat/multilingual-e5-small | MIT | 0.241 | 0.557 | 0.677 | 0.388 | 0.285 | 10.7 | 0.3 | -0.209 [-0.291, -0.127]; p=0.000 (Holm 0.000) * | -0.158 [-0.241, -0.076]; p=0.000 (Holm 0.011) * |
| ibm-granite/granite-embedding-278m-multilingual | Apache-2.0 | 0.196 | 0.411 | 0.532 | 0.304 | 0.234 | 11.1 | 0.7 | -0.253 [-0.329, -0.177]; p=0.000 (Holm 0.000) * | -0.304 [-0.386, -0.228]; p=0.000 (Holm 0.000) * |

* = Holm düzeltmesinden sonra da p < 0,05 (32 test: 16 sistem × Recall@1 ve Recall@5; BGE-M3 referans). Güven aralıkları ortak bootstrap indeksleriyle (10 000, tohum 0); p-değerleri tam iki yönlü McNemar. Düzeltmesiz bir GA sıfırı dışlasa bile Holm sonrası anlamlılık kaybolabilir.

### Reranker (BGE-M3 ve Bilge adaylarının ilk 20 parçası, bge-reranker-v2-m3)

| Sistem | R@1 | R@5 | R@10 | MRR | p50 ms | R@1 farkı (BGE-M3'e göre) | R@5 farkı |
|---|---|---|---|---|---|---|---|
| BGE-M3 + bge-reranker-v2-m3 (ilk 20 parça) | 0.386 | 0.684 | 0.785 | 0.526 | 107.9 | -0.063 [-0.139, +0.013]; p=0.132 | -0.032 [-0.095, +0.032]; p=0.424 |
| Bilge + bge-reranker-v2-m3 (ilk 20 parça) | 0.392 | 0.722 | 0.778 | 0.529 | 108.2 | -0.057 [-0.133, +0.019]; p=0.188 | +0.006 [-0.070, +0.082]; p=1.000 |

(Reranker satırları Holm ailesine dahil değil, yalnız ham p.)

### Sorguyu yazan modele göre Recall@1 (Claude n=79, Gemini/Neon n=79)

| Sistem | Claude sorguları | Gemini sorguları | fark |
|---|---|---|---|
| codefuse-ai/F2LLM-v2-4B | 0.582 | 0.430 | +0.152 |
| jinaai/jina-embeddings-v3-hf | 0.570 | 0.418 | +0.152 |
| jinaai/jina-embeddings-v5-text-nano | 0.532 | 0.418 | +0.114 |
| Qwen/Qwen3-Embedding-4B | 0.532 | 0.418 | +0.114 |
| BGE-M3 (dense) | 0.506 | 0.392 | +0.114 |
| ytu-ce-cosmos/turkish-e5-large | 0.519 | 0.354 | +0.165 |
| jinaai/jina-embeddings-v5-text-small | 0.481 | 0.354 | +0.127 |
| Snowflake/snowflake-arctic-embed-l-v2.0 | 0.519 | 0.316 | +0.203 |
| Bilge-embedding-1B | 0.494 | 0.291 | +0.203 |
| Alibaba-NLP/gte-multilingual-base | 0.481 | 0.304 | +0.177 |
| multilingual-e5-large | 0.468 | 0.304 | +0.165 |
| google/embeddinggemma-2 | 0.392 | 0.228 | +0.165 |
| Qwen3-Embedding-0.6B | 0.304 | 0.291 | +0.013 |
| intfloat/multilingual-e5-base | 0.380 | 0.203 | +0.177 |
| BM25 (Snowball kök) | 0.316 | 0.228 | +0.089 |
| intfloat/multilingual-e5-small | 0.266 | 0.215 | +0.051 |
| ibm-granite/granite-embedding-278m-multilingual | 0.228 | 0.165 | +0.063 |