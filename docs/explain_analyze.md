# EXPLAIN ANALYZE Performance Proof — Query 11 / 16

Comparing the raw 8-hour rolling ozone window query over `fact_air_hourly` against the indexed materialized view `mv_o3_daily_max8h`.

| Variant | Execution Time |
| :--- | :--- |
| **BEFORE** (raw window scan over `fact_air_hourly`) | **1694.677 ms** |
| **AFTER** (indexed materialized view `mv_o3_daily_max8h`) | **3.650 ms** |

## BEFORE Plan
```text
HashAggregate  (cost=51127.38..51627.38 rows=40000 width=38) (actual time=1683.739..1692.405 rows=19984.00 loops=1)
  Group Key: fact_air_hourly.city_id, ((fact_air_hourly.ts_utc AT TIME ZONE 'UTC'::text))::date
  Batches: 1  Memory Usage: 2065kB
  Buffers: shared hit=6556
  ->  WindowAgg  (cost=0.51..42776.07 rows=477218 width=46) (actual time=0.462..1473.050 rows=479616.00 loops=1)
        Window: w1 AS (PARTITION BY fact_air_hourly.city_id ORDER BY fact_air_hourly.ts_utc ROWS BETWEEN '7'::bigint PRECEDING AND CURRENT ROW)
        Storage: Memory  Maximum Storage: 17kB
        Buffers: shared hit=6556
        ->  Index Scan using fact_air_hourly_pkey on fact_air_hourly  (cost=0.42..32038.66 rows=477218 width=24) (actual time=0.313..522.211 rows=479616.00 loops=1)
              Filter: (o3_ugm3 IS NOT NULL)
              Index Searches: 1
              Buffers: shared hit=6556
Planning:
  Buffers: shared hit=101
Planning Time: 4.767 ms
Execution Time: 1694.677 ms
```

## AFTER Plan
```text
Seq Scan on mv_o3_daily_max8h  (cost=0.00..327.84 rows=19984 width=38) (actual time=0.058..2.820 rows=19984.00 loops=1)
  Buffers: shared hit=128
Planning:
  Buffers: shared hit=32 read=1
Planning Time: 1.651 ms
Execution Time: 3.650 ms
```
