import os
import re
import sys

# The SUSFS kernel-4.14 patch adds a SUS_PATH check to __d_lookup_rcu. On the Mint tree the
# fuzzy match drops that block among the local variable declarations, where "continue" is not
# inside a loop. This script removes the misplaced block and puts the check where it belongs:
# in the hash loop of __d_lookup_rcu and of __d_lookup_rcu_op_compare, before "*seqp = seq;".

path = os.path.join(sys.argv[1], "fs/dcache.c")
src = open(path, encoding="utf-8", errors="surrogateescape").read()

BLOCK = re.compile(
    r"#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n[ \t]*if \(dentry->d_inode && unlikely\(dentry->d_inode->i_state & INODE_STATE_SUS_PATH\)"
    r" && likely\(current->susfs_task_state & TASK_STRUCT_NON_ROOT_USER_APP_PROC\)\) \{\n[ \t]*continue;\n[ \t]*\}\n#endif\n")


def func_span(text, header):
    m = re.search(header, text, re.M)
    if not m:
        return None
    i = text.index("{", m.end())
    depth, j = 0, i
    while j < len(text):
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                return m.start(), j + 1
        j += 1
    return None


NEW = ("#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
       "\t\tif (dentry->d_inode && unlikely(dentry->d_inode->i_state & INODE_STATE_SUS_PATH) && "
       "likely(current->susfs_task_state & TASK_STRUCT_NON_ROOT_USER_APP_PROC)) {\n"
       "\t\t\tcontinue;\n\t\t}\n#endif\n")

changed = 0
for name, header in (("__d_lookup_rcu_op_compare", r"^static noinline struct dentry \*__d_lookup_rcu_op_compare\("),
                     ("__d_lookup_rcu", r"^struct dentry \*__d_lookup_rcu\(")):
    sp = func_span(src, header)
    if not sp:
        print("fix_dcache: %s not found" % name)
        sys.exit(1)
    body = src[sp[0]:sp[1]]
    body, removed = BLOCK.subn("", body)
    if "susfs_task_state" in body:
        print("fix_dcache: %s already has the check, skipping" % name)
        src = src[:sp[0]] + body + src[sp[1]:]
        continue
    if "*seqp = seq;" not in body:
        print("fix_dcache: anchor missing in %s" % name)
        sys.exit(1)
    body = body.replace("\t\t*seqp = seq;", NEW + "\t\t*seqp = seq;", 1)
    src = src[:sp[0]] + body + src[sp[1]:]
    changed += 1
    print("fix_dcache: %s: removed %d misplaced block(s), inserted the check" % (name, removed))

open(path, "w", encoding="utf-8", errors="surrogateescape").write(src)
