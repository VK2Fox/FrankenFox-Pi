#!/usr/bin/env python3
"""Build a full disk image from the verified official classic Pi-Star ZIP.
Requires Python 3, debugfs/e2fsck, PHP CLI with tokenizer, xz. No device access.
"""
import argparse, hashlib, os, re, shutil, struct, subprocess, sys, tempfile, zipfile
from pathlib import Path

REPO=Path(__file__).resolve().parent.parent
BASE="Pi-Star_RPi_V4.3.7_01-May-2026.img"
BASE_SHA="f41f861d8eba6cb614954afddd31b0f12f28436895881be246ca1c7f7455d8d0"
NAME="FrankenFox-Pi-v1.0-rc7.3-classic.img.xz"
CHUNK=4*1024*1024

def digest(p, algorithm="sha256"):
    h=hashlib.new(algorithm)
    with p.open("rb") as f:
        for b in iter(lambda:f.read(CHUNK),b""): h.update(b)
    return h.hexdigest()

def copy_range(src,dst,length):
    while length:
        b=src.read(min(CHUNK,length))
        if not b: raise ValueError("Truncated partition")
        dst.write(b);length-=len(b)

def quote(s):
    s=str(s)
    if '"' in s or '\n' in s or '\\' in s: raise ValueError("Unsupported debugfs path")
    return '"'+s+'"'

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("zip",type=Path)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    args.output.mkdir(parents=True,exist_ok=True);out=args.output.resolve()/NAME
    if out.exists():raise ValueError("Output already exists")
    if digest(args.zip)!=BASE_SHA:raise ValueError("Unexpected official ZIP SHA256")
    # Stay on the output filesystem, not a small /tmp.
    with tempfile.TemporaryDirectory(prefix="ff-build-",dir=args.output) as temp:
        work=Path(temp).resolve();image=work/BASE;part=work/"root.ext4"
        with zipfile.ZipFile(args.zip) as z:
            with z.open(BASE) as src,image.open("wb") as dst:shutil.copyfileobj(src,dst,CHUNK)
            md5=z.read(BASE+".md5sum").decode().split()[0]
        if digest(image,"md5")!=md5:raise ValueError("Base image MD5 mismatch")
        with image.open("rb") as f:
            mbr=f.read(512)
            if mbr[510:]!=b"\x55\xaa":raise ValueError("Invalid MBR")
            boot=mbr[446:462];root=mbr[462:478]
            start,count=struct.unpack_from("<II",root,8)
            if boot[4]!=12 or root[4]!=131 or not count:raise ValueError("Unexpected partition layout")
            offset,size=start*512,count*512
            if offset+size>image.stat().st_size:raise ValueError("Partition exceeds image")
            f.seek(offset)
            with part.open("wb") as dst:copy_range(f,dst,size)
        subprocess.run(["e2fsck","-fn",str(part)],check=True)
        def debug(command,write=False):
            p=subprocess.run(["debugfs",*(["-w"] if write else []),"-R",command,str(part)],capture_output=True,text=True,check=True)
            return p.stdout,p.stderr
        tree=work/"tree";tree.mkdir()
        _,err=debug("rdump /var/www/dashboard "+quote(tree))
        # Unprivileged debugfs cannot restore original numeric ownership to the staging tree.
        # Original on-disk metadata is independently checked before writes.
        errors=[s for s in err.splitlines() if "changing ownership" not in s and not s.startswith("debugfs ")]
        if errors:raise RuntimeError("\n".join(errors))
        web=tree/"dashboard"
        for p in [web,*web.rglob("*")]:
            if p.is_dir() and not p.is_symlink():p.chmod(p.stat().st_mode|0o700)
        def regular_files():
            return {p.relative_to(web):digest(p) for p in web.rglob("*")
                    if p.is_file() and not p.is_symlink() and ".git" not in p.parts}
        before=regular_files()
        # Reuse the exact installed RC7.3 modules from source.
        package=work/"classic-rc73";shutil.copytree(REPO/"classic-rc73",package,ignore=shutil.ignore_patterns("components","__pycache__"))
        components=package/"components";components.mkdir()
        for phase in ("classic-rc61","classic-rc7","classic-rc71","classic-rc72"):
            shutil.copytree(REPO/phase,components/phase,ignore=shutil.ignore_patterns("__pycache__"))
        sys.path.insert(0,str(package))
        import upgrade,voice
        for name,filename in upgrade.PHASES:
            backup=work/name;backup.mkdir();upgrade.load(name,filename).run(web,backup,"install")
        upgrade.apply_refresh(web,upgrade.load("classic-rc71","overlay.py"))
        for mark in (b"FrankenFox RC6.1",b"FrankenFox RC7 -->",b"FrankenFox RC7.1 branding",b"FrankenFox RC7.3 refresh"):
            if mark not in (web/"index.php").read_bytes():raise RuntimeError("Missing dashboard marker")
        if upgrade.MARKER not in (web/"admin/index.php").read_bytes():raise RuntimeError("Missing admin refresh")
        after=regular_files()
        if set(before)-set(after):raise RuntimeError("Unexpected removed dashboard file")
        changes={str(Path("/var/www/dashboard")/rel):web/rel for rel,sha in after.items() if before.get(rel)!=sha}
        def dump(path,dest):
            _,e=debug("dump "+quote(path)+" "+quote(dest))
            if not dest.is_file() or any(s for s in e.splitlines() if not s.startswith("debugfs ")):
                raise RuntimeError(f"Cannot extract {path}: {e}")
        config=work/"p25gateway";dump("/etc/p25gateway",config)
        audio=work/"audio";audio.mkdir()
        for name in voice.FILES:dump("/usr/local/etc/P25_Audio/"+name,audio/name)
        if not voice.valid_pair(audio,"en_GB"):raise RuntimeError("Invalid bundled P25 audio")
        config.write_bytes(voice.rewrite(config.read_bytes(),True,"en_GB",voice.DEFAULT))
        changes["/etc/p25gateway"]=config
        for target,source in sorted(changes.items()):
            st,_=debug("stat "+quote(target))
            if st:
                match=re.search(r"Type: regular\s+Mode:\s+(\d+).*?User:\s+(\d+)\s+Group:\s+(\d+).*?File ACL: 0\s+Links: 1\b",st,re.S)
                if not match:raise RuntimeError("Unexpected target metadata: "+target)
                mode,uid,gid=match.groups()
                if target.startswith("/var/www/dashboard/"):
                    original=work/"verify-original";dump(target,original)
                    if digest(original)!=before[Path(target).relative_to("/var/www/dashboard")]:raise RuntimeError("Staging mismatch "+target)
                    original.unlink()
                debug("rm "+quote(target),True)
            else:
                mode,uid,gid="0644","0","0"
            debug("write "+quote(source)+" "+quote(target),True)
            for key,val in (("mode","010"+mode.zfill(4)),("uid",uid),("gid",gid)):
                # debugfs mode field is the complete octal inode mode (regular file).
                if key=="mode":val=oct(0o100000|int(mode,8))
                debug("set_inode_field "+quote(target)+" "+key+" "+val.replace("0o","0"),True)
            verify=work/"verify-new";dump(target,verify)
            if digest(source)!=digest(verify):raise RuntimeError("Write verification failed: "+target)
            verify.unlink()
            actual,_=debug("stat "+quote(target))
            if not re.search(r"Type: regular\s+Mode:\s+"+mode+r"\b",actual) or not re.search(r"User:\s+"+uid+r"\s+Group:\s+"+gid+r"\b",actual):raise RuntimeError("Metadata verification failed "+target)
            print("Verified",target,flush=True)
        subprocess.run(["e2fsck","-fn",str(part)],check=True)
        with image.open("r+b") as dst,part.open("rb") as src:
            dst.seek(offset);copy_range(src,dst,size);dst.flush();os.fsync(dst.fileno())
            dst.seek(0)
            if dst.read(512)!=mbr:raise RuntimeError("MBR changed")
        # Keep the original partition table and boot filesystem; only root changed.
        with out.with_suffix(".partial").open("wb") as dst:
            subprocess.run(["xz","-T4","-3","-c",str(image)],stdout=dst,check=True)
        subprocess.run(["xz","-t",str(out.with_suffix(".partial"))],check=True)
        out.with_suffix(".partial").rename(out)
        (out.parent/"SHA256SUMS.txt").write_text(digest(out)+"  "+out.name+"\n")
        print("Image complete:",out,flush=True)
if __name__=="__main__":main()
