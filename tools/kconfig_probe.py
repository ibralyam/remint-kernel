#!/usr/bin/env python3
"""Inspect a KernelSU Kconfig.
usage: kconfig_probe.py <Kconfig>                 -> JSON on stdout
       kconfig_probe.py <Kconfig> has <SYMBOL>     -> exit 0 if the symbol exists, 1 otherwise
       kconfig_probe.py <Kconfig> coupled          -> prints true/false
       kconfig_probe.py <Kconfig> list <auto_hooks|susfs_features>   -> one symbol per line

coupled   True when KSU_SUSFS and KSU_MANUAL_HOOK are alternatives of the same `choice`
          (the SUSFS "inline hook" mode replaces the manual hook mode).
"""
import json, re, sys

txt = open(sys.argv[1], encoding="utf-8", errors="replace").read()
syms, choices, inchoice = [], [], False
for line in txt.split("\n"):
    s = line.strip()
    m = re.match(r"config\s+(\w+)", s)
    if m:
        syms.append(m.group(1))
        if inchoice:
            choices[-1].append(m.group(1))
    elif s.startswith("choice"):
        inchoice = True
        choices.append([])
    elif s.startswith("endchoice"):
        inchoice = False
out = {
    "has_manual_hook": "KSU_MANUAL_HOOK" in syms,
    "has_susfs": "KSU_SUSFS" in syms,
    "coupled": any("KSU_SUSFS" in c and "KSU_MANUAL_HOOK" in c for c in choices),
    "auto_hooks": [x for x in syms if x.startswith("KSU_MANUAL_HOOK_AUTO_")],
    "susfs_features": [x for x in syms if x.startswith("KSU_SUSFS_")],
}
allsyms = set(syms)
if len(sys.argv) > 3 and sys.argv[2] == "has":
    sys.exit(0 if sys.argv[3] in allsyms else 1)
if len(sys.argv) > 2 and sys.argv[2] == "coupled":
    print("true" if out["coupled"] else "false")
    sys.exit(0)
if len(sys.argv) > 3 and sys.argv[2] == "list":
    print("\n".join(out[sys.argv[3]]))
    sys.exit(0)
print(json.dumps(out))
