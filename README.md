# Re: Mint - GitHub Actions build (Galaxy A50) v4

One file does everything: `.github/workflows/remint.yml`.
It clones the Mint kernel source, installs the chosen root method, applies SUSFS and builds a flashable zip.

## Setup
1. Repo -> **Add file -> Create new file**, name `.github/workflows/remint.yml`, paste `remint.yml`, Commit.
   (Do not use "Upload files": the hidden `.github` folder is often dropped.)
2. **Actions -> Re-Mint build -> Run workflow**. The first run starts by itself as a dry run (no kernel build).

## Root methods (SUSFS is applied in every one of them)
| root | source | notes |
|---|---|---|
| `rksu-stock` | Mint's own RKSU submodule | + `10_enable_susfs_for_ksu.patch` |
| `kernelsu-next` | KernelSU-Next, branch `legacy` | + `10_enable_susfs_for_ksu.patch`; manager: KernelSU-Next |
| `sukisu-nova` | SukiSU-Nova, branch `builtin` (SukiSU-Ultra renamed) | SUSFS integration built in |
| `resukisu` | ReSukiSU tag `v4.2.0-rc3` = newest release before the rename to BakaSU (2026-10-05) | keeps the multi-manager support |
| `bakasu` | ReSukiSU/BakaSU `main` | newest |

`ksu_ref` overrides the branch/tag/commit of the root repo.

## SUSFS
- Source: `gitlab.com/simonpunk/susfs4ksu`, branch `kernel-4.14` (the non-GKI 4.14 patches). Change `susfs_ref`
  if you want another branch or tag.
- Step: copies `fs/*` and `include/linux/*`, applies `50_add_susfs_in_kernel-*.patch` (`patch -F3`), and for
  rksu-stock / kernelsu-next also the KernelSU-side patch. The kernel/KernelSU Kconfig symbols
  `KSU_SUSFS` and every `KSU_SUSFS_*` are switched on; `KSU_SUSFS_SUS_SU` is forced off (not supported on non-GKI).
- `susfs_strict` (default on): the run fails when a hunk is rejected. The artifact `logs-<root>` then holds
  `susfs_rejects/` and the patch logs; send them and the patch gets adapted to the Mint tree.
- If the driver's Kconfig makes `KSU_SUSFS` an alternative of `KSU_MANUAL_HOOK` (the coupled "inline" mode),
  the manual hooks are compiled under `CONFIG_KSU_SUSFS` as well, and the log says so.
- Userspace: install the SUSFS module (`sidex15/ksu_module_susfs`) matching the SUSFS version printed in the log.

## Dry run
Tick `dry_run` to stop after patching + Kconfig (about 3 minutes). Use it to test a root + SUSFS combination
before spending a full build.

## Other options
- `selinux`: enforcing / permissive (build.sh `-p`).
- `oc`: Re: Mint overclock source patch (little 2054 / big 2600 MHz).
- `variant`, `source_repo`, `source_ref`.

## Managers
- RKSU: RKSU manager / official KernelSU manager. KernelSU-Next: official KernelSU-Next manager.
- SukiSU-Nova: SukiSU-Nova manager (package `com.sukisu.nova`).
- ReSukiSU `v4.2.0-rc3`: ReSukiSU manager; also accepts the official KernelSU, RKSU, MKSU and SukiSU managers.
- BakaSU: BakaSU manager (accepts official KernelSU and KOWSU).

## License note
SUSFS is GPL-3.0 and the Linux kernel is GPL-2.0-only. Review this before distributing combined binaries or sources.

## Credits
Mint Kernel: TenSeventy7 / FreshROMs. KernelSU: tiann. RKSU: rsuntk. KernelSU-Next: rifsxd and contributors.
SukiSU-Ultra / SukiSU-Nova and ReSukiSU / BakaSU: ShirkNeko and contributors. SUSFS: simonpunk.
By ibralyam - t.me/ibralyam - github.com/ibralyam
