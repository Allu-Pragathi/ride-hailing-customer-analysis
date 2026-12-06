"""Download version 2 of the SubRide review dataset from Mendeley Data."""

from pathlib import Path
from urllib.request import Request, urlopen

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data" / "raw"
ZIP_FILE = DATA_DIR / "SubRide_v2.zip"
DOWNLOAD_URL = "https://data.mendeley.com/public-api/zip/3gsbkm8p8r/download/2"


def main() -> None:
    if ZIP_FILE.exists():
        print(f"Dataset archive already exists: {ZIP_FILE}")
        return
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    request = Request(DOWNLOAD_URL, headers={"User-Agent": "RideHailingReviewAnalytics/1.0"})
    with urlopen(request, timeout=90) as response, ZIP_FILE.open("wb") as output:
        while block := response.read(1024 * 256):
            output.write(block)
    print(f"Downloaded Mendeley Data v2 to {ZIP_FILE}")


if __name__ == "__main__":
    main()
