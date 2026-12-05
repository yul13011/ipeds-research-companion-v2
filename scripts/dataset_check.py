"""Before a push: does the dictionary folder match the published dataset revision? (owner decision, 2026-12-04)

    .venv\\Scripts\\python.exe scripts/dataset_check.py              # check against dataset_revision.txt
    .venv\\Scripts\\python.exe scripts/dataset_check.py <revision>   # check against another revision
    .venv\\Scripts\\python.exe scripts/dataset_check.py --install    # run it before every `git push` (pre-push hook)

The host reads the dictionary inside the downloaded database, so a dictionary change pushed as "code only" fails at
start-up (serve.py's dictionary check). This reads the published database's dictionary fingerprints from Hugging Face
by range requests (a few small reads, no 3.6 GB download) and compares them with the dictionary folder, the same
comparison serve.py makes at start-up. `dataset_revision.txt` holds the revision the code is meant to run with:
scripts/publish_dataset.py writes it, and Render's IPEDS_V2_DATASET_REVISION must be set to it.
Exit status 1 on a difference, so the pre-push hook stops the push.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config
import serve

REPO = "yul13011/ipeds-v2-data"
REVISION_FILE = ROOT / "dataset_revision.txt"
HOOK = "#!/bin/sh\n# installed by scripts/dataset_check.py --install\n.venv/Scripts/python.exe scripts/dataset_check.py || exit 1\n"


class Remote:
    """Read whole SQLite tables from a database file a page at a time; `read(offset, n)` gives the bytes. For a
    published revision, `Remote.at(revision)` reads by HTTP range requests."""

    def __init__(self, read):
        self.read = read
        self.pages = {}
        head = self.read(0, 100)
        self.size = struct.unpack(">H", head[16:18])[0] or 65536
        self.usable = self.size - head[20]

    @classmethod
    def at(cls, revision):
        import requests
        s = requests.Session()
        url = s.head(serve.URL.format(repo=REPO, revision=revision, name=serve.NAME), allow_redirects=True, timeout=60).url

        def read(offset, n):
            r = s.get(url, headers={"Range": f"bytes={offset}-{offset + n - 1}"}, timeout=60)
            if r.status_code != 206:
                raise RuntimeError(f"range request refused ({r.status_code})")
            return r.content
        return cls(read)

    def page(self, n):
        if n not in self.pages:
            self.pages[n] = self.read((n - 1) * self.size, self.size)
        return self.pages[n]

    def table(self, name):
        root = next(r[3] for r in self.rows(1) if r[0] == "table" and r[1] == name)
        return list(self.rows(root))

    def rows(self, n):                                   # a table b-tree: interior pages (5) and leaf pages (13)
        b = self.page(n)
        o = 100 if n == 1 else 0
        kind, cells = b[o], struct.unpack(">H", b[o + 3:o + 5])[0]
        start = o + (12 if kind == 5 else 8)
        for c in range(cells):
            at = struct.unpack(">H", b[start + 2 * c:start + 2 * c + 2])[0]
            if kind == 5:
                yield from self.rows(struct.unpack(">I", b[at:at + 4])[0])
            else:
                yield record(self.payload(b, at))
        if kind == 5:
            yield from self.rows(struct.unpack(">I", b[o + 8:o + 12])[0])

    def payload(self, b, i):
        size, i = varint(b, i)
        _, i = varint(b, i)
        u = self.usable
        if size <= u - 35:
            return b[i:i + size]
        m = ((u - 12) * 32 // 255) - 23
        k = m + ((size - m) % (u - 4))
        local = k if k <= u - 35 else m
        data, nxt = b[i:i + local], struct.unpack(">I", b[i + local:i + local + 4])[0]
        while len(data) < size:                          # overflow pages
            o = self.page(nxt)
            nxt = struct.unpack(">I", o[:4])[0]
            data += o[4:u]
        return data[:size]


def varint(b, i):
    v = 0
    for k in range(9):
        c = b[i + k]
        if k == 8:
            return (v << 8) | c, i + 9
        v = (v << 7) | (c & 0x7F)
        if c < 0x80:
            return v, i + k + 1


def record(p):
    end, i = varint(p, 0)
    types = []
    while i < end:
        t, i = varint(p, i)
        types.append(t)
    out, k = [], end
    for t in types:
        if t in (0, 8, 9):
            out.append(None if t == 0 else t - 8)
        elif t <= 6:
            n = (0, 1, 2, 3, 4, 6, 8)[t]
            out.append(int.from_bytes(p[k:k + n], "big", signed=True))
            k += n
        elif t == 7:
            out.append(struct.unpack(">d", p[k:k + 8])[0])
            k += 8
        else:
            n = (t - 12) // 2
            out.append(p[k:k + n].decode("utf-8") if t % 2 else p[k:k + n])
            k += n
    return out


def check(revision, folder=config.DICTIONARY):
    state = {r[0]: r[1] for r in Remote.at(revision).table("_dictionary_state")}
    return serve.mismatch_from_state(state, folder)


def main(args):
    if args[:1] == ["--install"]:
        hook = ROOT / ".git" / "hooks" / "pre-push"
        hook.write_text(HOOK, encoding="utf-8", newline="\n")
        print(f"installed {hook}")
        return 0
    revision = args[0] if args else REVISION_FILE.read_text(encoding="utf-8").split()[0]
    differs = check(revision)
    if differs:
        print(f"[dataset check] the dictionary differs from published revision {revision}:")
        print("\n".join("  " + d for d in differs))
        print("[dataset check] publish a new revision first (scripts/publish_dataset.py; UPDATING.md). Push stopped.")
        return 1
    print(f"[dataset check] the dictionary matches published revision {revision}; "
          f"Render's IPEDS_V2_DATASET_REVISION must be this id.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
