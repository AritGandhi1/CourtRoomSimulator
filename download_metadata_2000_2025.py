import boto3
import os
from botocore import UNSIGNED
from botocore.config import Config

BUCKET = "indian-supreme-court-judgments"
START_YEAR = 2000
END_YEAR = 2025
OUTPUT_DIR = "metadata/parquet"

s3 = boto3.client("s3", config=Config(signature_version=UNSIGNED))

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for year in range(START_YEAR, END_YEAR + 1):
        prefix = f"metadata/parquet/year={year}/"
        response = s3.list_objects_v2(Bucket=BUCKET, Prefix=prefix)
        objects = response.get("Contents", [])
        
        for obj in objects:
            key = obj["Key"]
            if not key.lower().endswith(".parquet"):
                continue
            
            filename = f"metadata_{year}.parquet"
            output_path = os.path.join(OUTPUT_DIR, filename)
            
            if not os.path.exists(output_path):
                print(f"Downloading: {key} -> {output_path}")
                s3.download_file(BUCKET, key, output_path)
            else:
                print(f"Skipped (exists): {output_path}")

if __name__ == "__main__":
    main()

