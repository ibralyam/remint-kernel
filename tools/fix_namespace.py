import sys, re, os
k, rej = sys.argv[1], sys.argv[2]
p = os.path.join(k, "fs/namespace.c")
s = open(p, encoding="utf-8", errors="surrogateescape").read()
if "susfs_def.h" in s:
    print("fix_namespace: already patched"); sys.exit(0)
groups, cur = [], None
for ln in open(rej, encoding="utf-8", errors="surrogateescape").read().split("\n"):
    if ln.startswith("@@"):
        if groups or cur: break
        continue
    if ln.startswith("+") and not ln.startswith("+++"):
        if cur is None: cur = []; groups.append(cur)
        cur.append(ln[1:])
    else:
        cur = None
if len(groups) != 2:
    print("fix_namespace: unexpected reject layout (%d groups)" % len(groups)); sys.exit(1)
a1 = "#include <linux/sched/task.h>\n"
a2 = "/* Maximum number of mounts in a mount namespace */\n"
if s.count(a1) != 1 or s.count(a2) != 1:
    print("fix_namespace: anchors not found"); sys.exit(1)
g1 = "\n".join(groups[0]) + "\n"
g2 = "\n".join(groups[1]).rstrip("\n") + "\n\n"
s = s.replace(a1, a1 + g1, 1).replace(a2, g2 + a2, 1)
open(p, "w", encoding="utf-8", errors="surrogateescape").write(s)
print("fix_namespace: applied the rejected hunk by hand")
