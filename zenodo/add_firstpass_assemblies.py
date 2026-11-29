#!/usr/bin/env python
"""Add assemblies_firstpass39.tar.zst (the 39 first-pass per-sample metaSPAdes assemblies, re-downloaded read-only from
KBase ws 275645 with reassembly_2026/local/fetch_assembly.py on 2026-11-27) to MANIFEST.tsv, README.md and
_shared/archive_contents.tsv.gz, replacing the manifest row that listed them as not deposited."""
import csv, gzip, hashlib, io, os, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
A = HERE.parent / "zenodo_staging_local/archives/assemblies_firstpass39.tar.zst"
PACK = HERE.parent / "zenodo_staging_local/work/firstpass_asm/pack"
NAME = A.name

def digest(alg):
    h = hashlib.new(alg)
    with open(A, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()

members = subprocess.run(["tar", "--zstd", "-tvf", str(A)], capture_output=True, text=True, check=True).stdout.splitlines()
files = [(l.split()[-1], int(l.split()[2])) for l in members if not l.startswith("d")]
size = A.stat().st_size
unc = sum(b for _, b in files)
assert sum(n.endswith(".fna") for n, _ in files) == 39
human = f"{size / 1e9:.2f} GB"
desc = ("The 39 first-pass per-sample assemblies (KBase metaSPAdes 3.15.3 on Trimmomatic 0.39 reads, contigs as stored in "
        "KBase narrative 275645), re-downloaded read-only on 2026-11-27 and verified against the KBase handle and node md5 "
        "and the Assembly object's contig ids, lengths and md5s (logs/<sample>.fetch.log). Comparator for the second pass; "
        "the first-pass MAGs (MAGs_firstpass_1324) and binning tables (binning_firstpass_kbase) refer to these contigs.")
with open(HERE / "MANIFEST.tsv") as f:
    rows = list(csv.reader(f, delimiter="\t"))
hdr = rows[0]
assert not any(r[0] == NAME for r in rows), "already added"
rows = [r for r in rows if not r[0].startswith("(not deposited) First-pass per-sample assemblies")]
new = dict.fromkeys(hdr, "")
new.update(archive=NAME, record="1", size_bytes=str(size), size=human, sha256=digest("sha256"), md5=digest("md5"),
           n_files=str(len(files)), uncompressed_bytes=str(unc), compression="zstd v1.5.5 -19 -T16",
           source_paths="KBase ws 275645 (first-pass Assembly objects; refs in binning_firstpass_kbase/<unit>/fetch.json)",
           description=desc, manuscript_use="Comparison of assembly passes (Methods, Table S7)", recommendation="include",
           location="workstation")
i = next(k for k, r in enumerate(rows) if r[0] == "assemblies_persample39.tar.zst")
rows.insert(i + 1, [new[c] for c in hdr])
with open(HERE / "MANIFEST.tsv", "w", newline="") as f:
    csv.writer(f, delimiter="\t", lineterminator="\n").writerows(rows)
txt = (HERE / "README.md").read_text()
line = next(l for l in txt.splitlines() if "`assemblies_persample39.tar.zst`" in l)
txt = txt.replace(line, line + f"\n| 1 | `{NAME}` | {human} | {len(files)} | {desc} |", 1)
txt = txt.replace(" The first-pass per-sample assemblies exist only in KBase narrative 275645.", "")
(HERE / "README.md").write_text(txt)
p = HERE / "_shared/archive_contents.tsv.gz"
old = gzip.open(p, "rt").read()
add = "".join(f"{NAME}\t{n}\t{b}\tKBase ws 275645 (fetch_assembly.py, 2026-11-27)\n" for n, b in files)
with gzip.open(p, "wt") as f:
    f.write(old + add)
print(NAME, human, len(files), "files; manifest, README and contents list updated")
