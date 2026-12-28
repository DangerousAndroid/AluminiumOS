# x86_64 direct boot on QEMU

**Actions → Package QEMU for x86_64** requires a native x86_64 build for QEMU `q35` with virtio storage. Exporting a disk preserves its contents, including the CPU architecture of the installed binaries.

1. Prepare a fresh GPT disk up to 32 GiB with `super` and `userdata` partitions. Partition numbers can vary. Use an x86_64 Android system and matching drivers. Only share files cleared for redistribution and never upload a disk containing personal data.
2. Save the matching Linux bzImage as `kernel`, the initial ramdisk as `initrd`, and the kernel arguments as one line in `cmdline`. Omit shell quotes and the `-append` option. Run `zip -j x86_64-boot.zip kernel initrd cmdline` in a clean directory.
3. For a local export, run `python3 .github/scripts/export_qcow2.py super_disk.img aluminiumos-x86_64 --boot x86_64-boot.zip` with Python 3.11+, `sfdisk` and `qemu-img`. For GitHub Actions, run `sha256sum super_disk.img x86_64-boot.zip` and supply the two public HTTPS links and hashes. You can gzip the disk for transfer. Its hash always covers the uncompressed bytes.

Extract `aluminiumos-x86_64` and run `sha256sum -c SHA256SUMS` before first use. `manifest.json` identifies version `1`, arch `x86_64` and machine `q35`. Use `qemu-system-x86_64` with KVM, a virtio QCOW2 drive for `super_disk.qcow2`, and the matching `-kernel`, `-initrd` and `-append` values.

The export checks the kernel's 64-bit boot flag. A device recovery image can have a valid disk layout and still depend on the original firmware and hardware. Test the actual userspace, graphics and supported app ABIs on the target machine before announcing compatibility.
