import json
import shutil
import sys
from pathlib import Path
from zipfile import ZipFile


def check_kernel(kernel, arch):
    with kernel.open("rb") as stream:
        header = stream.read(0x238)
    if arch == "arm64":
        if header[56:60] != b"ARM\x64":
            sys.exit("Expected an uncompressed arm64 Linux Image")
    else:
        # x86 boot protocol 2.12 introduced XLF_KERNEL_64 in xloadflags.
        if (len(header) < 0x238 or header[0x202:0x206] != b"HdrS"
                or int.from_bytes(header[0x206:0x208], "little") < 0x20C
                or not header[0x236] & 1):
            sys.exit("Expected an x86_64 Linux bzImage")


def package_boot(arch):
    machines = {"arm64": "virt", "x86_64": "q35"}
    if arch not in machines:
        sys.exit("Unsupported guest architecture")
    dest = Path("package")
    limits = {"kernel": 128 << 20, "initrd": 256 << 20, "cmdline": 4096}
    if arch == "arm64":
        limits["virt.dtb"] = 2 << 20

    with ZipFile("boot.zip") as archive:
        if sorted(archive.namelist()) != sorted(limits):
            sys.exit(f"Missing or unexpected files for {arch}. Expected: {', '.join(limits)}")
        for name, limit in limits.items():
            if not 0 < archive.getinfo(name).file_size <= limit:
                sys.exit(f"Invalid size for {name}")
            with archive.open(name) as source, (dest / name).open("xb") as out:
                shutil.copyfileobj(source, out)

    check_kernel(dest / "kernel", arch)
    if arch == "arm64":
        dtb = (dest / "virt.dtb").read_bytes()
        if dtb[:4] != b"\xd0\x0d\xfe\xed" or not 40 <= int.from_bytes(dtb[4:8], "big") <= len(dtb):
            sys.exit("Invalid device tree")
    cmdline = (dest / "cmdline").read_text(encoding="utf-8").strip()
    if not cmdline or not cmdline.isprintable():
        sys.exit("Expected a single line of kernel arguments in cmdline")
    manifest = {"version": 1, "arch": arch, "machine": machines[arch]}
    (dest / "manifest.json").write_text(json.dumps(manifest) + "\n", encoding="utf-8")


if __name__ == "__main__":
    package_boot(sys.argv[1])
