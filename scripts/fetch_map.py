import pyarrow.dataset as ds, pyarrow.parquet as pq, pyarrow.fs as fs, os, sys
R="overturemaps-us-west-2/release/2026-12-16.0"; B=(72.813,19.037,72.829,19.052)
s3=fs.S3FileSystem(anonymous=True,region="us-west-2",proxy_options=os.environ.get("HTTPS_PROXY"))
th,ty=sys.argv[1:3]; f=ds.field; q=(f("bbox","xmin")<B[2])&(f("bbox","xmax")>B[0])&(f("bbox","ymin")<B[3])&(f("bbox","ymax")>B[1])
t=ds.dataset(f"{R}/theme={th}/type={ty}",filesystem=s3,format="parquet").to_table(filter=q); pq.write_table(t,f"raw/{ty}.parquet"); print(ty,t.num_rows)
