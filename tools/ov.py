import duckdb
con=duckdb.connect()
con.sql("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial; SET s3_region='us-west-2';")
con.sql("""
COPY (
SELECT id, names.primary AS name, taxonomy.primary AS cat, taxonomy.alternates AS alt, basic_category,
 confidence, operating_status, ST_X(geometry) AS lon, ST_Y(geometry) AS lat,
 addresses[1].freeform AS addr, addresses[1].locality AS locality,
 phones[1] AS phone, websites[1] AS web, brand.names.primary AS brand,
 list_transform(sources, lambda s: s.dataset) AS src
FROM read_parquet('s3://overturemaps-us-west-2/release/2026-11-18.0/theme=places/type=place/*', hive_partitioning=1)
WHERE bbox.xmin BETWEEN 46.5 AND 48.6 AND bbox.ymin BETWEEN 28.5 AND 30.15
) TO 'ov_kw.parquet' (FORMAT parquet);
""")
print(con.sql("select count(*) from 'ov_kw.parquet'"))
