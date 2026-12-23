import pyarrow.dataset as ds, pyarrow.parquet as pq, pyarrow.fs as fs, pyarrow.compute as pc, os,sys,time
R="overturemaps-us-west-2/release/2026-12-16.0"
B=(72.74,19.29,72.92,19.48)
s3=fs.S3FileSystem(anonymous=True,region="us-west-2",proxy_options=os.environ.get("HTTPS_PROXY") or None, tls_ca_file_path="/root/.ccr/ca-bundle.crt") if 'tls_ca_file_path' in fs.S3FileSystem.__init__.__doc__ or 0 else fs.S3FileSystem(anonymous=True,region="us-west-2",proxy_options=os.environ.get("HTTPS_PROXY"))
for th,ty in [("transportation","segment"),("buildings","building"),("base","water"),("base","land_use"),("base","land"),("base","infrastructure"),("places","place"),("divisions","division")]:
    t=time.time()
    d=ds.dataset(f"{R}/theme={th}/type={ty}",filesystem=s3,format="parquet")
    b=ds.field
    f=(b("bbox","xmin")<B[2])&(b("bbox","xmax")>B[0])&(b("bbox","ymin")<B[3])&(b("bbox","ymax")>B[1])
    tb=d.to_table(filter=f); pq.write_table(tb,f"raw/{ty}.parquet")
    print(ty,tb.num_rows,round(time.time()-t),tb.column_names,flush=True)
