"""Download one year of FAA Service Difficulty Reports.

Source page: https://www.faa.gov/av-info/download_SDR
"""

import hashlib
import urllib.request
from pathlib import Path

from readiness.config import FAA_DIR

FAA_YEAR = 2025
FAA_URL = f"https://external.apic4e.faa.gov/sdrs/retrieve/SDR-{FAA_YEAR}.csv"
FAA_FILE = FAA_DIR / f"SDR-{FAA_YEAR}.csv"

# The file behind the numbers in the README. The FAA may correct old reports, which changes this.
EXPECTED_SHA256 = "b66cd12ec29fe0420fd5fb76435d865ef2195637c41ba9837021d3f30278e4a4"


def download_faa() -> Path:
    FAA_DIR.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(FAA_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        content = response.read()
    FAA_FILE.write_bytes(content)

    if hashlib.sha256(content).hexdigest() != EXPECTED_SHA256:
        print("Warning: the FAA has changed this file, so counts may differ from the README.")
    return FAA_FILE
