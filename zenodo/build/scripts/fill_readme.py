"""README.md = README.template.md + the archive table and record totals from MANIFEST.tsv."""
import csv, json, os
F = os.path.expanduser("~/Documents/MicrobiomeNotebooks/salterns/zenodo_staging_local/final")
rows = [r for r in csv.DictReader(open(f"{F}/MANIFEST.tsv"), delimiter="\t") if r["record"] != "-"]
rec_name = {"1": "genomes, assemblies, binning, QC, abundance", "2": "genes, annotations, read surveys, community KO profile, models",
            "3": "OPTIONAL regenerable intermediates"}
t = ["| Record | Archive | Size | Files | Contents |", "|---|---|---|---|---|"]
for r in sorted(rows, key=lambda r: (r["record"], r["archive"])):
    t.append(f"| {r['record']} | `{r['archive']}` | {r['size']} | {int(r['n_files']):,} | {r['description'].replace('|', '/')} |")
tot = {}
for r in rows:
    tot.setdefault(r["record"], [0, 0]); tot[r["record"]][0] += int(r["size_bytes"]); tot[r["record"]][1] += 1
recs = "; ".join(f"record {k} ({rec_name[k]}): {v[1]} archives, {v[0]/1e9:.2f} GB" for k, v in sorted(tot.items()))
recs += f". Total of records 1 + 2: {sum(v[0] for k, v in tot.items() if k != '3')/1e9:.2f} GB; with record 3: {sum(v[0] for v in tot.values())/1e9:.2f} GB."
s = open(f"{F}/README.template.md").read().replace("__ARCHIVE_TABLE__", "\n".join(t)).replace("__RECORDS__", recs)
open(f"{F}/README.md", "w").write(s)
print(recs)
