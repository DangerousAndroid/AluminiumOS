# ARM64 direct boot on QEMU

Use **Actions → Package QEMU for ARM64** for a fresh ARM64 build that boots on QEMU `virt` with GICv3. Only publish files cleared for redistribution. The disk includes `userdata`; never share a disk from a personal VM.

1. Start with the raw `super_disk.img` from `create_disk.sh`. Save the matching uncompressed Linux Image as `kernel`, the initial ramdisk as `initrd`, and the device tree as `virt.dtb`. Put the kernel arguments in `cmdline` on a single line, without shell quotes or the `-append` option. Use the values from a working direct boot of this build.
2. Run `zip -j arm64-boot.zip kernel initrd virt.dtb cmdline` in a clean directory. Run `sha256sum super_disk.img arm64-boot.zip`.
3. Supply the two public HTTPS links and the corresponding hashes. You can gzip the disk for transfer. Its hash always covers the raw bytes.

Extract the `aluminiumos-arm64` artifact and run `sha256sum -c SHA256SUMS` before first use. `manifest.json` identifies version `1`, arch `arm64` and machine `virt`. Load `kernel`, `initrd`, `virt.dtb` and `cmdline` with QEMU's `-kernel`, `-initrd`, `-dtb` and `-append` options. Attach `super_disk.qcow2` as a QCOW2 virtio disk at PCI address `04.0`.

Keep the CPU count and RAM consistent with the device tree. This package covers direct boot only. It does not include Trusty firmware or persistent RPMB state. Confirm Android boots with video and input before sharing a build as tested.
