import os
import sys

# The SUSFS kernel-4.14 patch for fs/notify/fdinfo.c was written for a newer 4.14 stable tree.
# On Mint two things break:
#   1. inotify_mark_user_mask() does not exist (Mint computes the mask inline).
#   2. The label "out_seq_printf:" ends up directly before a declaration ("u32 mask = ..."),
#      which is not valid C.
# Fix: use the inline expression and declare "mask" at the top of the block.

path = os.path.join(sys.argv[1], "fs/notify/fdinfo.c")
src = open(path, encoding="utf-8", errors="surrogateescape").read()
n = 0

if "inotify_mark_user_mask(mark)" in src:
    src = src.replace("inotify_mark_user_mask(mark)", "(mark->mask & IN_ALL_EVENTS)")
    n += 1

decl = "\t\tu32 mask = mark->mask & IN_ALL_EVENTS;\n"
top = "\tif (inode) {\n#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
if decl in src and top in src:
    src = src.replace(decl, "\t\tmask = mark->mask & IN_ALL_EVENTS;\n", 1)
    src = src.replace(top, "\tif (inode) {\n\t\tu32 mask;\n#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n", 1)
    n += 1
elif decl in src:
    print("fix_fdinfo: declaration found but the block start differs")
    sys.exit(1)

open(path, "w", encoding="utf-8", errors="surrogateescape").write(src)
print("fix_fdinfo: %d change(s)" % n)
