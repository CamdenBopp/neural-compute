"""Enumerate credited per-asset sources without downloading collection archives."""
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import io
import json
import random
import re
from urllib.parse import quote
from urllib.request import urlopen

import pyarrow.parquet as parquet

HF = "https://huggingface.co/datasets/"
CATALOGS = {
    "Google Scanned Objects": "gso-objects",
    "Smithsonian Open Access": "smithsonian-3d-objects",
    "Amazon Berkeley Objects": "abo-3d-objects",
    "Scenario 3D Collection": "scenario-3d-objects",
}
LICENSES = {"CC-BY-4.0": "https://creativecommons.org/licenses/by/4.0/",
            "CC0-1.0": "https://creativecommons.org/publicdomain/zero/1.0/"}
PRIORITY = re.compile(r"\b(figurines?|miniatures?|statues?|sculptures?|statuettes?|busts?|toys?|"
                      r"animals?|characters?|dolls?|ornaments?|collectibles?|puppets?|trinkets?|"
                      r"vases?|mugs?|bowls?|bottles?|vessels?|decor|tabletop)\b", re.I)
FIGURINE = re.compile(r"\b(figurines?|miniatures?|statues?|sculptures?|statuettes?|"
                      r"busts?|dolls?|puppets?|characters?)\b", re.I)


def url(repo, path):
    return f"{HF}{repo}/resolve/main/{quote(path)}"


def read(repo, path, cap=32 * 1024**2):
    with urlopen(url(repo, path), timeout=20) as response:
        data = response.read(cap + 1)
    if len(data) > cap:
        raise ValueError(f"Metadata exceeds budget for {repo}/{path}")
    return data


def asset(source, oid, title, creator, license, license_url, original, download, group, keywords):
    return dict(source=source, id=oid, title=title, creator_credit=creator, license=license,
                license_url=license_url, source_url=original, download_url=download, group=group,
                figurine_keyword=bool(FIGURINE.search(keywords)), priority=bool(PRIORITY.search(keywords)))


def catalog(source, slug):
    repo = f"hugging-3d/{slug}"
    config = json.loads(read(repo, "collection.json"))
    reader = parquet.ParquetFile(io.BytesIO(read(repo, "catalog.parquet")))
    columns = {"object_id", "name", "description", "category", "license", "credit",
               "source_url", "group", "max_dim_cm", "preview_glb_bytes"}
    rows = reader.read(columns=sorted(columns.intersection(reader.schema_arrow.names))).to_pylist()
    for row in rows:
        if row["license"] not in LICENSES or (row["max_dim_cm"] or 0) > 42:
            continue
        oid = row["object_id"]
        path = config["paths"]["preview_glb"].format(id=oid)
        title = row.get("name") or oid
        text = " ".join(str(row.get(key) or "") for key in ("name", "category", "description"))
        yield asset(source, oid, title, row["credit"], row["license"], LICENSES[row["license"]],
                    row.get("source_url") or f"{HF}{repo}/tree/main/objects/{quote(oid)}",
                    url(repo, path), row.get("group") or oid, text)


def thingiverse():
    repo = "Thingi10K/Thingi10K"
    def rows(path):
        return list(csv.DictReader(io.StringIO(read(repo, f"metadata/{path}.csv").decode("utf-8-sig", errors="replace"))))
    context = {row["Thing ID"]: row for row in rows("contextual_data")}
    tags = {}
    for row in rows("tag_data"):
        tags.setdefault(row["Thing ID"], []).append(row["Tag"])
    for row in rows("input_summary"):
        thing = row["Thing ID"]
        details = context.get(thing, {})
        creator = details.get("Author")
        if not creator or row["License"] != "Creative Commons - Attribution":
            continue
        title = details.get("Name") or f"Thing {thing}"
        text = f"{title} {details.get('Category')} {' '.join(tags.get(thing, []))}"
        oid = row["ID"]
        yield asset("Thingi10K", oid, title, creator, row["License"],
                    None, f"https://www.thingiverse.com/thing:{thing}",
                    url(repo, f"raw_meshes/{oid}.stl"), thing, text)


def objaverse(shard):
    repo = "allenai/objaverse"
    entries = json.loads(gzip.decompress(read(repo, f"metadata/{shard}.json.gz")))
    for oid, row in entries.items():
        if row.get("license") not in ("by", "cc0"):
            continue
        creator = row.get("user") or {}
        credit = creator.get("displayName") or creator.get("username")
        if not credit:
            continue
        title = row.get("name") or oid
        text = " ".join([title, *(tag["name"] for tag in row["tags"])])
        if not PRIORITY.search(text):
            continue
        license = "CC-BY-4.0" if row["license"] == "by" else "CC0-1.0"
        yield asset("Objaverse 1.0", oid, title, credit, license, LICENSES[license],
                    row["viewerUrl"], url(repo, f"glbs/{shard}/{oid}.glb"),
                    creator.get("username") or credit, text)


def low_poly(source, slug):
    repo = f"codepawl/{slug}"
    rows = (json.loads(line) for line in read(repo, "metadata.jsonl").splitlines() if line)
    for row in rows:
        license = row.get("license")
        creator = row.get("authors")
        if not creator or license not in (*LICENSES, "CC-BY-3.0"):
            continue
        title = row["title"]
        kit = row.get("kit", "")
        kind = row.get("category", row.get("kind", ""))
        text = f"{title} {kit} {kind}"
        creature_pack = re.search(r"\b(animals?|monsters?|enemies|characters?|alien|creatures?|robots?)\b", kit, re.I)
        if not PRIORITY.search(text) and not creature_pack and kind not in ("animals", "characters", "food", "objects"):
            continue
        if re.search(r"\b(weapons?|guns?|rifles?|buildings?)\b", text, re.I):
            continue
        path = row["files"]["engine"]
        original = row.get("source_url") or f"{HF}{repo}"
        license_url = row.get("license_url") or LICENSES.get(license)
        if not license_url:
            continue
        yield asset(source, row["id"], title, creator, license, license_url, original,
                    url(repo, path), row.get("kit_slug") or creator, text)


def listings(shards, supplemental=False, expanded=False):
    jobs = [(name, lambda name=name, slug=slug: list(catalog(name, slug))) for name, slug in CATALOGS.items()]
    jobs.append(("Thingi10K", lambda: list(thingiverse())))
    jobs.extend((f"Objaverse {i}", lambda i=i: list(objaverse(f"000-{i:03d}"))) for i in range(shards))
    if supplemental or expanded:
        packs = {"Kenney": "kenney-glb", "Quaternius": "quaternius-glb", "Google Poly Archive": "google-poly-glb"}
        low_poly_jobs = [(name, lambda name=name, slug=slug: list(low_poly(name, slug)))
                         for name, slug in packs.items()]
        jobs = jobs + low_poly_jobs if expanded else low_poly_jobs
    grouped = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        for name, future in [(name, pool.submit(read_source)) for name, read_source in jobs]:
            try:
                for item in future.result():
                    grouped.setdefault(item["source"], []).append(item)
            except Exception as error:
                print(f"Catalog {name}: {error}", flush=True)
    for name, objects in grouped.items():
        rng = random.Random(7123)
        rng.shuffle(objects)
        objects.sort(key=lambda row: (row["figurine_keyword"], row["priority"]), reverse=True)
        print(name, "eligible assets", len(objects), "figurine keywords", sum(x["figurine_keyword"] for x in objects), flush=True)
    return grouped
