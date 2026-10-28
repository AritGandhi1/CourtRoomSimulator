import boto3
import os

from botocore import UNSIGNED
from botocore.config import Config


BUCKET = "indian-supreme-court-judgments"

START_YEAR = 2000  # was 2018 (issue C5); downloads are resume-safe
END_YEAR = 2025

OUTPUT_DIR = "sc_2000_2025"


# Public S3 bucket — no AWS credentials required
s3 = boto3.client(
    "s3",
    config=Config(signature_version=UNSIGNED)
)


def download_year(year):

    prefix = f"data/pdf/year={year}/english/"

    year_dir = os.path.join(OUTPUT_DIR, str(year))
    os.makedirs(year_dir, exist_ok=True)

    print(f"\n===== YEAR {year} =====")
    print(f"S3: {prefix}")

    continuation_token = None

    total = 0
    downloaded = 0
    skipped = 0

    while True:

        if continuation_token:
            response = s3.list_objects_v2(
                Bucket=BUCKET,
                Prefix=prefix,
                ContinuationToken=continuation_token
            )
        else:
            response = s3.list_objects_v2(
                Bucket=BUCKET,
                Prefix=prefix
            )

        objects = response.get("Contents", [])

        for obj in objects:

            key = obj["Key"]

            if not key.lower().endswith(".pdf"):
                continue

            total += 1

            filename = os.path.basename(key)
            output_path = os.path.join(year_dir, filename)

            # Resume-safe
            if os.path.exists(output_path):
                skipped += 1
                continue

            print(f"Downloading: {filename}")

            s3.download_file(
                BUCKET,
                key,
                output_path
            )

            downloaded += 1

        if response.get("IsTruncated"):
            continuation_token = response["NextContinuationToken"]
        else:
            break

    print(f"Total PDFs : {total}")
    print(f"Downloaded : {downloaded}")
    print(f"Skipped    : {skipped}")


def main():

    for year in range(START_YEAR, END_YEAR + 1):
        download_year(year)

    print("\n===== DOWNLOAD COMPLETE =====")


if __name__ == "__main__":
    main()