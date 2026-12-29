"""Download the Olist dataset from Kaggle and unpack it into data/raw."""
import io
import urllib.request
import zipfile

from db import RAW

URL = "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce"


def main():
    if len(list(RAW.glob("*.csv"))) == 9:
        print("Data is already in", RAW)
        return
    RAW.mkdir(parents=True, exist_ok=True)
    print("Downloading about 45 MB from Kaggle...")
    with urllib.request.urlopen(URL, timeout=120) as reply:
        archive = zipfile.ZipFile(io.BytesIO(reply.read()))
    for name in archive.namelist():
        if name.endswith(".csv") and "/" not in name and "\\" not in name:
            (RAW / name).write_bytes(archive.read(name))
    print("Saved", len(list(RAW.glob("*.csv"))), "files to", RAW)


if __name__ == "__main__":
    main()
