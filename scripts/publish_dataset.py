"""Publish data/ipeds_v2.sqlite to the public Hugging Face dataset the host downloads from (Part 6f).

    .venv\\Scripts\\python.exe scripts/publish_dataset.py

Needs `huggingface_hub` in .venv (not in requirements.txt: the host doesn't need it) and the owner's Hugging Face login
(`.venv\\Scripts\\hf.exe auth login`; the token stays in the user folder). Writes the file's SHA-256 beside it, commits
both in one commit (retried if the connection drops), and prints the commit id to put in Render's IPEDS_V2_DATASET_REVISION, and writes it to dataset_revision.txt (commit it
with the code; the pre-push check, scripts/dataset_check.py, compares the dictionary with that revision). The README is kept as it is on the dataset.
"""
import hashlib
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config

REPO = "yul13011/ipeds-v2-data"


def main():
    from huggingface_hub import HfApi
    db = config.LOCAL_DB
    digest = hashlib.sha256()
    with open(db, "rb") as f:
        for block in iter(lambda: f.read(16 << 20), b""):
            digest.update(block)
    from huggingface_hub import CommitOperationAdd
    api = HfApi()
    with tempfile.TemporaryDirectory() as d:          # the database and its checksum in one commit, so a revision never
        checksum = Path(d) / "ipeds_v2.sqlite.sha256"  # holds one without the other
        checksum.write_text(f"{digest.hexdigest()}  ipeds_v2.sqlite\n", encoding="utf-8")
        for attempt in range(1, 6):                    # the connection to Hugging Face drops now and then (2026-12-01);
            try:                                       # a retry doesn't resend data already uploaded
                info = api.create_commit(repo_id=REPO, repo_type="dataset", commit_message="ipeds_v2.sqlite and checksum",
                                         operations=[CommitOperationAdd("ipeds_v2.sqlite.sha256", str(checksum)),
                                                     CommitOperationAdd("ipeds_v2.sqlite", str(db))])
                break
            except Exception as exc:
                if attempt == 5:
                    raise
                print(f"attempt {attempt} failed ({type(exc).__name__}); retrying in 20 s", flush=True)
                time.sleep(20)
    (ROOT / "dataset_revision.txt").write_text(info.oid + "\n", encoding="utf-8")   # read by scripts/dataset_check.py
    print(f"sha256 {digest.hexdigest()}\nIPEDS_V2_DATASET_REVISION = {info.oid} (written to dataset_revision.txt)")


if __name__ == "__main__":
    main()
