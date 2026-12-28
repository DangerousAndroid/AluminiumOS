import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def check_disk(disk):
    if not disk.is_file() or not 0 < disk.stat().st_size <= 32 << 30:
        sys.exit("Expected a raw disk of at most 32 GiB")
    subprocess.run(["sfdisk", "--verify", disk], check=True)
    table = json.loads(subprocess.check_output(["sfdisk", "--json", disk]))["partitiontable"]
    names = [part.get("name") for part in table["partitions"]]
    if table["label"] != "gpt" or names.count("super") != 1 or "userdata" not in names:
        sys.exit("Expected a GPT disk with super and userdata partitions")


def check_kernel(kernel):
    with kernel.open("rb") as stream:
        header = stream.read(0x238)
    # x86 boot protocol 2.12 introduced XLF_KERNEL_64 in xloadflags.
    if (
        len(header) < 0x238
        or header[0x202:0x206] != b"HdrS"
        or int.from_bytes(header[0x206:0x208], "little") < 0x20C
        or not header[0x236] & 1
    ):
        sys.exit("Expected an x86_64 Linux bzImage")


def package_boot(boot, dest, storage):
    limits = {"kernel": 128 << 20, "initrd": 256 << 20, "cmdline": 4096}

    with ZipFile(boot) as archive:
        if sorted(archive.namelist()) != sorted(limits):
            sys.exit(f"Expected exactly these x86_64 boot files: {', '.join(limits)}")
        for name, limit in limits.items():
            if not 0 < archive.getinfo(name).file_size <= limit:
                sys.exit(f"Invalid size for {name}")
            with archive.open(name) as source, (dest / name).open("xb") as out:
                shutil.copyfileobj(source, out)

    check_kernel(dest / "kernel")
    cmdline = (dest / "cmdline").read_text(encoding="utf-8").strip()
    if not cmdline or not cmdline.isprintable():
        sys.exit("Expected a single line of kernel arguments in cmdline")
    manifest = {"version": 1, "arch": "x86_64", "machine": "q35", "storage": storage}
    (dest / "manifest.json").write_text(json.dumps(manifest) + "\n", encoding="utf-8")


def export(disk, output, boot, storage):
    if output.exists() or output.is_symlink():
        sys.exit(f"Output already exists: {output}")
    disk = disk.resolve()
    check_disk(disk)
    with TemporaryDirectory(dir=output.parent) as staging:
        dest = Path(staging) / "package"
        dest.mkdir()
        if boot:
            package_boot(boot, dest, storage)
        image = dest / "super_disk.qcow2"
        subprocess.run(["qemu-img", "convert", "-f", "raw", "-O", "qcow2", "-c", disk, image], check=True)
        subprocess.run(["qemu-img", "check", "-f", "qcow2", image], check=True)
        subprocess.run(["qemu-img", "compare", "-f", "raw", "-F", "qcow2", disk, image], check=True)
        sums = []
        for path in sorted(dest.iterdir()):
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            sums.append(f"{digest}  {path.name}\n")
        (dest / "SHA256SUMS").write_text("".join(sums), encoding="ascii")
        dest.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export a raw Android disk for QEMU")
    parser.add_argument("disk", type=Path, help="uncompressed GPT disk")
    parser.add_argument("output", type=Path, help="new package directory")
    parser.add_argument("--boot", type=Path, help="ZIP with the matching x86_64 boot files")
    parser.add_argument("--storage", choices=("virtio", "nvme"), help="disk controller required at boot")
    args = parser.parse_args()
    if args.storage and not args.boot:
        parser.error("--storage requires --boot")
    export(args.disk, args.output, args.boot, args.storage or "virtio")
