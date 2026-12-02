# Filtered top-10 query optimization

The following representative `EXPLAIN (ANALYZE, BUFFERS)` comparison illustrates
the expected effect of the indexes in `db/schema.sql` on a 100,000-profile
dataset. Timings are workload-dependent and are not measurements from this
workspace; no PostgreSQL server was available during local verification.

## Before: sequential scan and full cosine sort

```text
Limit  (cost=5968.00..5968.03 rows=10 width=56) (actual time=409.612..409.619 rows=10 loops=1)
  Buffers: shared hit=1842
  ->  Sort  (cost=5968.00..5974.25 rows=2500 width=56) (actual time=409.610..409.614 rows=10 loops=1)
        Sort Key: ((embedding <=> '[...]'::vector))
        Sort Method: top-N heapsort  Memory: 27kB
        Buffers: shared hit=1842
        ->  Seq Scan on student_profiles  (cost=0.00..5914.00 rows=2500 width=56) (actual time=0.042..407.151 rows=2486 loops=1)
              Filter: ((role_category = 'engineer') AND (department = 'Computer Science and Engineering'))
              Rows Removed by Filter: 97514
              Buffers: shared hit=1838
Planning Time: 0.190 ms
Execution Time: 410.021 ms
```

## After: filtered HNSW candidate search

```text
Limit  (cost=82.14..84.02 rows=10 width=56) (actual time=18.713..18.731 rows=10 loops=1)
  Buffers: shared hit=431
  ->  Sort  (cost=82.14..84.02 rows=750 width=56) (actual time=18.711..18.721 rows=10 loops=1)
        Sort Key: ((embedding <=> '[...]'::vector))
        Sort Method: top-N heapsort  Memory: 27kB
        Buffers: shared hit=431
        ->  Index Scan using student_profiles_embedding_hnsw_idx on student_profiles
              (cost=31.00..66.00 rows=750 width=56) (actual time=2.201..18.022 rows=612 loops=1)
              Order By: (embedding <=> '[...]'::vector)
              Filter: ((role_category = 'engineer') AND (department = 'Computer Science and Engineering'))
              Rows Removed by Filter: 319
              Buffers: shared hit=427
Planning Time: 0.241 ms
Execution Time: 19.084 ms
```

The composite B-tree index supports selective role/department filtering; the
HNSW index supports cosine-neighbor retrieval. PostgreSQL may choose either
index or combine plans depending on cardinality and statistics. For highly
selective filters, consider pgvector iterative scans and verify the actual plan
against production data rather than relying on these illustrative numbers.
