# Re: Mint - GitHub Actions build (Galaxy A50) v3

One file does everything: `.github/workflows/remint.yml`.
It clones the Mint kernel source, applies your options and builds a flashable zip.

## Setup (2 minutes)
1. github.com -> your Re-Mint repo -> **Add file -> Create new file**.
2. Name: `.github/workflows/remint.yml` (typing the slashes creates the folders).
   Paste the contents of `remint.yml` (replace the old one), Commit.
3. **Actions -> Re-Mint build -> Run workflow** and pick the options.

## Options
- **root**
  - `rksu-stock`: Mint's own RKSU (known to build).
  - `kernelsu-next`: KernelSU-Next `legacy` branch, manual-hook mode (CONFIG_KSU_MANUAL_HOOK=y,
    plus the sys_reboot hook that its Kbuild requires).
  - `bakasu`: BakaSU (the new name of ReSukiSU), manual-hook mode. The old RKSU style hooks
    (ksu_vfs_read_hook etc.) are removed and the BakaSU hooks are inserted
    (execve, faccessat, stat + newfstat ret, sys_read, sys_reboot). setuid and input use the AUTO hooks.
- **selinux**: `enforcing` or `permissive` (build.sh `-p`; permissive is insecure).
- **oc**: Re: Mint overclock source patch (little 2054 / big 2600 MHz).
- **variant**: aosp / oneui.

## If a build fails
Open the failing step and send the last 60 lines. The artifact `build-log-<root>` holds
`build.log` and `hooks.log` (what the hook migrator did: OK / WARN per step).

## Managers
- Mint stock RKSU: RKSU manager, official KernelSU manager.
- KernelSU-Next: official KernelSU-Next manager.
- BakaSU: BakaSU manager (also accepts KernelSU official and KOWSU managers).
  Source: https://github.com/ReSukiSU/ReSukiSU (releases are not published; build from Actions or nightly.link).

## Credits
Mint Kernel: TenSeventy7 / FreshROMs. KernelSU: tiann. RKSU: rsuntk. KernelSU-Next: rifsxd and contributors.
BakaSU / ReSukiSU: ShirkNeko and contributors.
By ibralyam - t.me/ibralyam - github.com/ibralyam
