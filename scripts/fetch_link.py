import pyarrow.dataset as ds, pyarrow.parquet as pq, pyarrow.fs as fs, os
s3=fs.S3FileSystem(anonymous=True,region="us-west-2",proxy_options=os.environ.get("HTTPS_PROXY")); f=ds.field; B=(72.80,19.005,72.84,19.052)
q=(f("bbox","xmin")<B[2])&(f("bbox","xmax")>B[0])&(f("bbox","ymin")<B[3])&(f("bbox","ymax")>B[1])&f("class").isin(["motorway","trunk","motorway_link","trunk_link"])
t=ds.dataset("overturemaps-us-west-2/release/2026-12-16.0/theme=transportation/type=segment",filesystem=s3,format="parquet").to_table(filter=q,columns=["id","geometry","names","class","road_flags"]); pq.write_table(t,"raw/link.parquet"); print(t.num_rows)
