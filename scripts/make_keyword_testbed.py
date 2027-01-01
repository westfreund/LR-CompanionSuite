"""Build a small library to try LR-KeywordCraft on, out of a real one.

A synthetic catalog cannot be opened in Lightroom, and whether Lightroom is
content with what was written is the one question no test here can answer. So
this takes a real library, keeps twenty photographs of it, **copies their files**
and sorts them into folders whose names show every case the tool knows. The
result is a library of its own: nothing in it points at the original any more,
so not even *Save Metadata to Files* could reach the real photographs.

    python scripts/make_keyword_testbed.py REAL.lrcat ~/Pictures/LR-KeywordCraft-Test

The real library is only read, and has to be closed in Lightroom. Delete the
folder when you are done; nothing in it is precious.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from lrcompanion.catalog.db import open_catalog  # noqa: E402
from lrcompanion.catalog.writer import CatalogWriter  # noqa: E402
from lrcompanion.metasearch.subset import reduce_catalog  # noqa: E402

LIBRARY = "Fujifilm Test"
PICTURES = "Bilder"

#: Folder, and how many photographs go into it.
FOLDERS = (
    ("2026-09/2026-09-20 Bilderschule", 4),
    ("RAW/2026-09-07 Hafen - Nacht", 4),
    ("RAW/2026.09.11 Messe München", 3),
    ("2026/2026-09-19...26 Herbstreise", 3),
    ("2026/2026-11-21 Weihnachtsmarkt", 3),
    ("Portfolio", 3),
)

#: Tables that describe folders which are not in the small library any more.
FOLDER_TABLES = (
    "AgLibraryFolderStackImage",
    "AgLibraryFolderStackData",
    "AgLibraryFolderStack",
    "AgLibraryFolderLabel",
    "AgLibraryFolderFavorite",
    "AgFolderContent",
)


def candidates(source: Path, wanted: int) -> list:
    """Photographs whose file is there, without masks or virtual copies."""
    found = []
    with open_catalog(source) as conn:
        for row in conn.query(
            "select i.id_local as image, f.id_local as file, f.idx_filename as name,"
            " r.absolutePath || o.pathFromRoot || f.idx_filename as path"
            " from Adobe_images i join AgLibraryFile f on f.id_local = i.rootFile"
            " join AgLibraryFolder o on o.id_local = f.folder"
            " join AgLibraryRootFolder r on r.id_local = o.rootFolder"
            " left join Adobe_imageDevelopSettings d on d.image = i.id_local"
            " where i.masterImage is null and i.fileFormat in ('RAW', 'JPG', 'DNG')"
            " and coalesce(d.hasAIMasks, 0) = 0"
            " and not exists (select 1 from Adobe_images c where c.masterImage = i.id_local)"
            " order by i.captureTime, i.id_local"
        ):
            if Path(row["path"]).is_file() and row["name"] not in {f["name"] for f in found}:
                found.append(dict(row))
                if len(found) == wanted:
                    break
    return found


def build(source: Path, target: Path) -> Path:
    wanted = sum(count for _name, count in FOLDERS)
    photos = candidates(source, wanted)
    if len(photos) < wanted:
        raise SystemExit("only {n} usable photographs in {s}".format(n=len(photos), s=source))
    catalog = target / "{n}.lrcat".format(n=LIBRARY)
    reduce_catalog(source, catalog, {p["image"] for p in photos}, with_data=False, repoint=False)

    with open_catalog(catalog, writable=True) as conn:
        writer = CatalogWriter(conn)
        root = writer.ensure_root_folder(str(target / PICTURES), PICTURES)
        conn.connection.execute(
            "update AgLibraryRootFolder set relativePathFromCatalog = ? where id_local = ?",
            (PICTURES + "/", root),
        )
        waiting = iter(photos)
        for name, count in FOLDERS:
            folder = writer.ensure_folder(root, tuple(name.split("/")))
            directory = target / PICTURES / name
            directory.mkdir(parents=True, exist_ok=True)
            for _ in range(count):
                photo = next(waiting)
                original = Path(photo["path"])
                shutil.copyfile(original, directory / photo["name"])
                sidecar = original.with_suffix(".xmp")
                if sidecar.is_file():
                    shutil.copyfile(sidecar, directory / sidecar.name)
                writer.reparent_file(photo["file"], folder.id_local)
        db = conn.connection
        present = {r[0] for r in conn.query("select name from sqlite_master where type = 'table'")}
        for table in FOLDER_TABLES:
            if table in present:
                db.execute("delete from {t}".format(t=table))
        db.execute("delete from AgLibraryFolder where rootFolder <> ?", (root,))
        db.execute("delete from AgLibraryRootFolder where id_local <> ?", (root,))
        writer.commit()
        if not conn.integrity_ok():
            raise SystemExit("the small library did not pass its check")
    return catalog


def main(argv) -> int:
    if len(argv) != 3:
        print(__doc__)
        return 2
    source, target = (Path(text).expanduser().resolve() for text in argv[1:])
    if target.exists() and any(target.iterdir()):
        print("{t} is not empty -- refusing to build into it.".format(t=target))
        return 1
    catalog = build(source, target)
    print("Test library ready: {c}".format(c=catalog))
    print("  lrkey gui '{c}'".format(c=catalog))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
