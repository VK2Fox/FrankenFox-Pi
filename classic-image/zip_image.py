#!/usr/bin/env python3
"""Package the full XZ disk image as a ZIP containing a raw flashable .img."""
import argparse
import hashlib
import lzma
from pathlib import Path
import shutil
import zipfile

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    args=parser.parse_args()
    src=args.image
    if not src.name.endswith(".img.xz"):
        parser.error("expected an .img.xz file")
    out=src.with_suffix(".zip")
    partial=out.with_name(out.name+".partial")
    with zipfile.ZipFile(partial,"w",compression=zipfile.ZIP_DEFLATED,
                         compresslevel=3,allowZip64=True) as archive:
        with lzma.open(src,"rb") as raw, archive.open(src.stem,"w",force_zip64=True) as target:
            shutil.copyfileobj(raw,target,4*1024*1024)
    with zipfile.ZipFile(partial) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("ZIP CRC verification failed")
        with archive.open(src.stem) as raw:
            if raw.read(512)[510:512]!=b"\x55\xaa":
                raise RuntimeError("Missing MBR signature")
    partial.replace(out)
    with out.open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    print(digest+"  "+out.name)
    (out.parent/"SHA256SUMS-ZIP.txt").write_text(digest+"  "+out.name+"\n")
if __name__=="__main__":
    main()
