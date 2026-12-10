# Re: Mint - GitHub Actions build (Galaxy A50)

One file does everything: `.github/workflows/remint.yml`.
It clones the Mint kernel source at build time, applies the Re: Mint options and builds a flashable zip.

## Setup (2 minutes)
1. github.com -> New repository -> `Re-Mint` (public) -> create.
2. In the repo: **Add file -> Create new file**. In the name box type exactly
   `.github/workflows/remint.yml` (typing the slashes creates the folders).
   Paste the contents of `remint.yml` from this kit, then **Commit changes**.
   (Do not use "Upload files": the hidden `.github` folder is often dropped.)
3. **Settings -> Actions -> General**: allow all actions, then Save.
4. Open the **Actions** tab. The first run starts by itself (stock RKSU, no OC) to prove the pipeline.
5. Later runs: Actions -> "Re-Mint build" -> **Run workflow**. Pick root / variant / OC.
6. When green, download the artifact zip from the run page and flash it in TWRP.

If a step is red, open it and send me the last 60 lines.

## Roots
- `rksu-stock`  Mint's own RKSU. Managers: RKSU (rsuntk), official KernelSU, MKSU.
- `kernelsu-next`  Manager: official KernelSU-Next.
- `resukisu`  Experimental (needs hook migration). Managers: ReSukiSU, official KernelSU, RKSU, MKSU, SukiSU.
  ReSukiSU's manager is built from https://github.com/ReSukiSU/ReSukiSU (fork it and run its manager workflow).

## Credits
Mint Kernel: TenSeventy7 / FreshROMs. KernelSU: tiann. RKSU: rsuntk. KernelSU-Next: rifsxd and contributors.
ReSukiSU / SukiSU-Ultra: ShirkNeko and contributors.
By ibralyam - t.me/ibralyam - github.com/ibralyam
