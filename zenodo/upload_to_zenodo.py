#!/usr/bin/env python
"""Upload the staged salterns deposit (MANIFEST.tsv) to Zenodo as DRAFT records. Never publishes.

  upload_to_zenodo.py create      create the draft records (ids kept in zenodo_state.json) with their metadata
  upload_to_zenodo.py upload      for each archive of each record: copy it from poplar if missing, check its sha256
                                  against MANIFEST.tsv, upload it to the record's bucket, and check Zenodo's md5;
                                  then the shared files (README.md, MANIFEST.tsv, archive_contents.tsv.gz; the MAG
                                  tables in record 1). Re-running skips files Zenodo already holds with the right md5.
  upload_to_zenodo.py replace F.. delete these plain files (e.g. README.md MANIFEST.tsv) from every draft; then run
                                  upload, which sends the current local versions
  upload_to_zenodo.py status      list each draft's files and links

The token is read from ~/.config/zenodo (one line) and never printed. Publishing mints a DOI and is left to the user,
after the author list and the manuscript title are completed in the Zenodo web form.
Run: ~/Documents/py_venv/bin/python upload_to_zenodo.py <command>
"""
import csv
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
API = "https://zenodo.org/api"
STATE = HERE / "zenodo_state.json"
LOCAL = HERE.parent / "zenodo_staging_local" / "archives"
POPLAR = "/scratch1/afreiburger/salterns_2026/zenodo_staging"
TOKEN = Path("~/.config/zenodo").expanduser().read_text().strip()
H = {"Authorization": f"Bearer {TOKEN}"}
PARTS = {
    "1": "part 1 of 3: MAGs, assemblies, binning, quality and taxonomy",
    "2": "part 2 of 3: gene calls, annotations, read surveys, community gene profiles and metabolic models",
    "3": "part 3 of 3: DIAMOND hit tables of the read surveys",
}
SHARED = ["README.md", "MANIFEST.tsv", "archive_contents.tsv.gz"]
RECORD1_EXTRA = ["MAGs_final_1455.tsv", "MAGs_firstpass_1324.tsv", "MAGs_original_450.tsv"]


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def manifest():
    with open(HERE / "MANIFEST.tsv") as f:
        return [r for r in csv.DictReader(f, delimiter="\t") if r["record"] in PARTS]


def state():
    return json.load(open(STATE)) if STATE.exists() else {}


def metadata(part):
    m = json.load(open(HERE / "zenodo_metadata.json"))["metadata"]
    m["title"] = f"{m['title']} ({PARTS[part]})"
    d = m["description"]
    d = d.replace("https://github.com/ModelSEED/MicrobiomeNotebooks (folder salterns/)",
                  "https://github.com/freiburgermsu/salterns (also in https://github.com/ModelSEED/MicrobiomeNotebooks, "
                  "folder salterns/)")
    d = d.replace("<p>TODO: if the deposit is split over several records, state here which record this is and link the "
                  "others.</p>",
                  f"<p>This record is {PARTS[part]}. The three records together form the deposit; MANIFEST.tsv (in "
                  "each record) lists every archive and the record that holds it.</p>")
    m["description"] = d
    m["related_identifiers"] = [{"identifier": "https://github.com/freiburgermsu/salterns", "relation": "isSupplementTo",
                                 "scheme": "url", "resource_type": "software"}] + m["related_identifiers"]
    return m


def create():
    st = state()
    for part in PARTS:
        if part in st:
            log("record", part, "exists:", st[part]["id"]); continue
        r = requests.post(f"{API}/deposit/depositions", headers=H, json={"metadata": metadata(part)})
        r.raise_for_status()
        d = r.json()
        st[part] = {"id": d["id"], "bucket": d["links"]["bucket"], "html": d["links"]["html"]}
        json.dump(st, open(STATE, "w"), indent=1)
        log("created draft", part, d["id"])


def remote_files(dep_id):
    r = requests.get(f"{API}/deposit/depositions/{dep_id}/files", headers=H)
    r.raise_for_status()
    return {f["filename"]: f["checksum"] for f in r.json()}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def fetch(name, sub="archives"):
    dst = (LOCAL if sub == "archives" else HERE / "_shared") / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        src = f"poplar:{POPLAR}/{sub}/{name}" if sub else f"poplar:{POPLAR}/{name}"
        log("copy from poplar:", name)
        subprocess.run(["rsync", "-a", "--partial", "-e", "ssh -o BatchMode=yes", src, str(dst)], check=True)
    return dst


def put(bucket, path, name):
    size = path.stat().st_size
    for attempt in range(1, 5):
        try:
            with open(path, "rb") as f:
                r = requests.put(f"{bucket}/{name}", data=f, headers=dict(H, **{"Content-Length": str(size)}),
                                 timeout=(60, 7200))
            r.raise_for_status()
            return r.json()
        except Exception as e:                                      # network: retry with back-off
            log("upload failed", name, f"attempt {attempt}:", type(e).__name__, str(e)[:200])
            time.sleep(2 ** attempt * 15)
    raise RuntimeError(f"upload failed 4 times: {name}")


def upload():
    st = state()
    rows = manifest()
    for part in PARTS:
        dep = st[part]
        have = remote_files(dep["id"])
        todo = [(r["archive"], r["md5"], r["sha256"], "archives") for r in rows if r["record"] == part]
        todo += [(n, None, None, "") for n in SHARED + (RECORD1_EXTRA if part == "1" else [])]
        for name, want_md5, want_sha, sub in todo:
            if name in have and (want_md5 is None or have[name] == want_md5):
                log("record", part, "already has", name); continue
            p = HERE / name if (sub == "" and (HERE / name).exists()) else fetch(name, sub)
            if want_sha:
                got = sha256(p)
                assert got == want_sha, f"sha256 mismatch for {name}; not uploaded"
            want = want_md5 or md5(p)
            log("record", part, "uploading", name, f"{p.stat().st_size / 1e9:.2f} GB")
            res = put(dep["bucket"], p, name)
            got_md5 = res.get("checksum", "").replace("md5:", "")
            assert got_md5 == want, f"Zenodo md5 {got_md5} != {want} for {name}"
            log("record", part, "OK", name)
    log("all uploads done")


def replace(names):
    """Delete the named plain files from every draft so that `upload` re-sends the current local versions."""
    for part, dep in state().items():
        r = requests.get(f"{API}/deposit/depositions/{dep['id']}/files", headers=H)
        r.raise_for_status()
        for f in r.json():
            if f["filename"] in names:
                requests.delete(f"{API}/deposit/depositions/{dep['id']}/files/{f['id']}", headers=H).raise_for_status()
                log("record", part, "removed old", f["filename"])


def status():
    for part, dep in state().items():
        files = remote_files(dep["id"])
        print(f"record {part}: draft {dep['id']}  {dep['html']}  ({len(files)} files)")
        for n in sorted(files):
            print("   ", n)


if __name__ == "__main__":
    if sys.argv[1] == "replace":
        replace(set(sys.argv[2:]))
    else:
        {"create": create, "upload": upload, "status": status}[sys.argv[1]]()
