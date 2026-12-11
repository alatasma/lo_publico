# Rendimiento de la API (medido en local)

> **Aviso (2026-12-09):** estas mediciones son de la capa v1 (`lp_public`, 825.243 procesos, solo Andalucía). La aplicación usa hoy `lp_public_v2` (3.564.858 procesos). No se ha regenerado este informe (`app/backend/perf_report.py` lo sobrescribe); los tests de rendimiento (presupuesto 1,5 s por petición) **pasan sobre v2** (`docs/stabilization/06-tests.md`).

Base: 825.243 procesos publicados (vistas materializadas de `lp_public`). Cada caso: 1 calentamiento + 5 mediciones.
Presupuesto de las pruebas automáticas: 1,5 s por petición. Límite de tiempo por consulta en el rol de la aplicación: 8 s.

| Caso | Mediana | Peor |
|---|---|---|
| Buscador: texto | 26 ms | 27 ms |
| Buscador: aproximado (sin coincidencia exacta) | 129 ms | 135 ms |
| Buscador: 4 filtros combinados | 10 ms | 10 ms |
| Buscador: sin filtros, página 50 | 211 ms | 212 ms |
| Buscador: por empresa (texto) | 63 ms | 63 ms |
| Buscador: por organismo (texto) | 271 ms | 273 ms |
| Buscador: organismo grande por id | 151 ms | 154 ms |
| Agregación temporal | 2 ms | 2 ms |
| Indicadores de portada | 53 ms | 55 ms |
| Organismos: búsqueda | 2 ms | 2 ms |
| Empresas: búsqueda | 5 ms | 5 ms |
| Territorio | 1 ms | 1 ms |
| Ficha de proceso | 1 ms | 1 ms |
| Ficha de organismo (el mayor) | 717 ms | 739 ms |
| Ficha de empresa (la mayor) | 159 ms | 159 ms |

## Consultas lentas (> 500 ms)

- Ficha de organismo (el mayor): 739 ms

## Plan de la consulta principal del buscador (texto + 3 filtros)

```
Limit  (cost=8764.74..8838.58 rows=3 width=332) (actual time=6.833..7.099 rows=25 loops=1)
  Buffers: shared hit=1589
  ->  Result  (cost=8764.74..8838.58 rows=3 width=332) (actual time=6.832..7.098 rows=25 loops=1)
        Buffers: shared hit=1589
        ->  Sort  (cost=8764.74..8764.75 rows=3 width=268) (actual time=6.773..6.774 rows=25 loops=1)
              Sort Key: p.reference_date DESC NULLS LAST, p.id
              Sort Method: top-N heapsort  Memory: 45kB
              Buffers: shared hit=1386
              ->  Bitmap Heap Scan on mv_process p  (cost=4588.71..8764.72 rows=3 width=268) (actual time=5.752..6.737 rows=86 loops=1)
                    Recheck Cond: ((to_tsvector('spanish'::regconfig, ((COALESCE(title, ''::text) || ' '::text) || COALESCE(file_number, ''::text))) @@ '''obras'''::tsquery) AND (reference_date >= '2024-01-01'::date) AND (reference_date < '2025-01-01'::date))
                    Filter: ((province_code = 'ES617'::text) AND (contract_type = 'Obras'::text))
                    Rows Removed by Filter: 458
                    Heap Blocks: exact=539
                    Buffers: shared hit=1380
                    ->  BitmapAnd  (cost=4588.71..4588.71 rows=1135 width=0) (actual time=5.708..5.708 rows=0 loops=1)
                          Buffers: shared hit=841
                          ->  Bitmap Index Scan on mv_process_fts  (cost=0.00..69.90 rows=8060 width=0) (actual time=0.420..0.420 rows=7729 loops=1)
                                Index Cond: (to_tsvector('spanish'::regconfig, ((COALESCE(title, ''::text) || ' '::text) || COALESCE(file_number, ''::text))) @@ '''obras'''::tsquery)
                                Buffers: shared hit=7
                          ->  Bitmap Index Scan on mv_process_date  (cost=0.00..4518.56 rows=116213 width=0) (actual time=5.017..5.017 rows=116296 loops=1)
                                Index Cond: ((reference_date >= '2024-01-01'::date) AND (reference_date < '2025-01-01'::date))
                                Buffers: shared hit=834
        SubPlan 1
          ->  Aggregate  (cost=12.41..12.42 rows=1 width=32) (actual time=0.007..0.007 rows=1 loops=25)
                Buffers: shared hit=103
                ->  Limit  (cost=12.37..12.38 rows=2 width=164) (actual time=0.006..0.006 rows=1 loops=25)
                      Buffers: shared hit=103
                      ->  Sort  (cost=12.37..12.38 rows=2 width=164) (actual time=0.006..0.006 rows=1 loops=25)
                            Sort Key: s.result_id, s."position"
                            Sort Method: quicksort  Memory: 25kB
                            Buffers: shared hit=103
                            ->  Index Scan using mv_rs_process on mv_result_supplier s  (cost=0.42..12.36 rows=2 width=164) (actual time=0.005..0.005 rows=1 loops=25)
                                  Index Cond: (process_id = p.id)
                                  Buffers: shared hit=100
        SubPlan 2
          ->  Aggregate  (cost=12.17..12.19 rows=1 width=32) (actual time=0.006..0.006 rows=1 loops=25)
                Buffers: shared hit=100
                ->  Index Scan using mv_result_process on mv_result r  (cost=0.42..12.16 rows=2 width=8) (actual time=0.005..0.005 rows=1 loops=25)
                      Index Cond: (process_id = p.id)
                      Buffers: shared hit=100
```

## Índices (solo sobre vistas materializadas de `lp_public`; ningún índice nuevo en los esquemas originales)

- `mv_process`: GIN de texto completo (español) sobre objeto + expediente; GIN de trigramas sobre el objeto (búsqueda aproximada);
  B-tree por fecha, por organismo + fecha, por filtros (fuente, tipo, procedimiento, provincia) y por expediente (prefijo).
- `mv_result_supplier`: por proveedor + proceso y por proceso. `mv_supplier_name` y `mv_body`: trigramas sobre el nombre.
- Indicadores y series: cubo precalculado `mv_cube` (2.541 filas), sin recorrer los 825 k procesos en cada petición.
