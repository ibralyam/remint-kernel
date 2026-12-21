#!/usr/bin/env bash
# usage: apply_susfs.sh <kernel_dir> <root> <susfs_repo> <susfs_ref> <strict:true|false>
# Applies the SUSFS kernel-side patch (fs/ + include/linux/ + 50_add_susfs_in_kernel-*.patch) and,
# for roots that do not carry SUSFS themselves (rksu-stock, kernelsu-next), 10_enable_susfs_for_ksu.patch.
set -uo pipefail
K="$(cd "$1" && pwd)"; ROOT="$2"; REPO="$3"; REF="$4"; STRICT="${5:-true}"
W="$(pwd)"
rm -rf "$W/susfs" "$W/susfs_rejects"; mkdir -p "$W/susfs_rejects"
git clone --depth 1 -b "$REF" "$REPO" "$W/susfs" || { echo "FAIL: cannot clone SUSFS ($REPO @ $REF)"; exit 2; }
P="$W/susfs/kernel_patches"
echo "--- SUSFS kernel_patches:"; ls -R "$P" | head -40
ver=$(grep -rh "define SUSFS_VERSION" "$P" 2>/dev/null | head -1)
echo "SUSFS version: ${ver:-unknown}"
KP=$(ls "$P"/50_add_susfs_in_kernel-*.patch 2>/dev/null | head -1)
[ -n "$KP" ] || { echo "FAIL: no 50_add_susfs_in_kernel-*.patch in $REF"; exit 2; }
echo "kernel patch: $(basename "$KP")"

cp -v "$P"/fs/* "$K/fs/"
cp -v "$P"/include/linux/* "$K/include/linux/"

fail=0
run_patch() {   # <dir> <patchfile> <label>
  local dir="$1" pf="$2" label="$3"
  ( cd "$dir" && patch -p1 -F3 --no-backup-if-mismatch --dry-run < "$pf" > "$W/susfs_$label.dry.log" 2>&1 ); local drc=$?
  ( cd "$dir" && patch -p1 -F3 --no-backup-if-mismatch < "$pf" > "$W/susfs_$label.log" 2>&1 ); local rc=$?
  echo "[$label] dry-run rc=$drc, apply rc=$rc"
  grep -E "FAILED|rejects|Hunk #[0-9]+ FAILED|can't find file" "$W/susfs_$label.log" | head -40
  local fixed=0
  local rej0="$dir/fs/namespace.c.rej"
  if [ "$label" = "kernel" ] && [ -f "$rej0" ] && [ -f "$W/tools/fix_namespace.py" ]; then
    if python3 -I "$W/tools/fix_namespace.py" "$dir" "$rej0"; then rm -f "$rej0" "$dir/fs/namespace.c.orig"; fixed=1; fi
  fi
  if [ "$label" = "kernel" ] && [ -f "$W/tools/fix_dcache.py" ]; then
    python3 -I "$W/tools/fix_dcache.py" "$dir" || fail=1
  fi
  if [ "$label" = "kernel" ] && [ -f "$W/tools/fix_fdinfo.py" ]; then
    python3 -I "$W/tools/fix_fdinfo.py" "$dir" || fail=1
  fi
  local rej; rej=$(cd "$dir" && find . -name '*.rej' | head -100)
  if [ -n "$rej" ]; then
    echo "[$label] rejected hunks in:"; echo "$rej"
    ( cd "$dir" && for r in $rej; do mkdir -p "$W/susfs_rejects/$label/$(dirname "$r")"; mv "$r" "$W/susfs_rejects/$label/$r"; done )
    for r in $rej; do echo "----- reject: $label/$r"; head -60 "$W/susfs_rejects/$label/$r" 2>/dev/null; done
    fail=1
  elif [ $rc -ne 0 ] && [ "$fixed" != "1" ]; then
    fail=1
  fi
}
run_patch "$K" "$KP" kernel

case "$ROOT" in
  rksu-stock|kernelsu-next)
    KSP="$P/KernelSU/10_enable_susfs_for_ksu.patch"
    if [ -f "$KSP" ]; then run_patch "$K/KernelSU" "$KSP" ksu
    else echo "WARN: $KSP missing"; fail=1; fi ;;
  *)
    echo "Root '$ROOT' carries its own SUSFS integration: no 10_enable_susfs_for_ksu.patch" ;;
esac

echo "SUSFS_RESULT=$fail"
if [ "$fail" -ne 0 ] && [ "$STRICT" = "true" ]; then
  echo "FAIL: SUSFS patching had rejects (strict mode). See the susfs-rejects artifact."
  exit 3
fi
exit 0
