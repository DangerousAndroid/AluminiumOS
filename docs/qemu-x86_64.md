# x86_64 direct boot on QEMU

**Actions → Package QEMU for x86_64** requires a native x86_64 build for QEMU `q35` with virtio storage. The ARM64 build in this repository cannot supply that system. Exporting a disk preserves its contents, including the CPU architecture of the installed binaries.

1. Prepare a fresh `super_disk.img` with the partition layout from `create_disk.sh` (`super` at partition 5). Use an x86_64 Android system and matching drivers. Only share files cleared for redistribution and never upload a disk containing personal data.
2. Save the matching Linux bzImage as `kernel`, the initial ramdisk as `initrd`, and the kernel arguments as one line in `cmdline`. Omit shell quotes and the `-append` option. Run `zip -j x86_64-boot.zip kernel initrd cmdline` in a clean directory.
3. Run `sha256sum super_disk.img x86_64-boot.zip`. Supply the two public HTTPS links and hashes. You can gzip the disk for transfer. Its hash always covers the uncompressed bytes.

Extract `aluminiumos-x86_64` and run `sha256sum -c SHA256SUMS` before first use. `manifest.json` identifies version `1`, arch `x86_64` and machine `q35`. Use `qemu-system-x86_64` with KVM, a virtio QCOW2 drive for `super_disk.qcow2`, and the matching `-kernel`, `-initrd` and `-append` values.

The export checks the kernel's 64-bit boot flag. Test the actual userspace, graphics and supported app ABIs on the target machine before announcing compatibility. ARM-only app libraries require a translator in the Android image.
