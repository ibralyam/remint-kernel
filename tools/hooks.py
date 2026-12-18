#!/usr/bin/env python3
"""KernelSU hook migration for the Mint 4.14 source tree.

usage: hooks.py <root> <kernel_dir>
  root = kernelsu-next | bakasu | resukisu | sukisu-nova  (the last three share the BakaSU style hooks)

kernelsu-next  keep Mint's classic hooks, make sure the sys_reboot hook exists
               (KernelSU-Next legacy refuses to build without it).
bakasu         remove the old RKSU style hooks (ksu_vfs_read_hook etc.) and insert the
               BakaSU manual-integrate hooks:  execve, faccessat, stat (+newfstat ret),
               sys_read, sys_reboot.  setuid / input are handled by the AUTO Kconfig hooks.
Every step prints OK / SKIP / WARN so the build log shows what happened.
"""
import os
import re
import sys

root, kdir = sys.argv[1], sys.argv[2]
os.chdir(kdir)
problems = []


def rd(p):
    return open(p, encoding="utf-8", errors="surrogateescape").read()


def wr(p, s):
    open(p, "w", encoding="utf-8", errors="surrogateescape").write(s)


def log(kind, msg):
    print("[%s] %s" % (kind, msg))
    if kind in ("WARN", "FAIL"):
        problems.append(msg)


def find_proto(name):
    """Return the parameter text of the driver's definition/declaration of <name>."""
    pat = re.compile(r"\b%s\s*\(([^;{)]*)\)\s*[;{]" % re.escape(name))
    for dp, _, fs in os.walk("KernelSU/kernel"):
        for f in fs:
            if f.endswith((".c", ".h")):
                m = pat.search(rd(os.path.join(dp, f)))
                if m:
                    return " ".join(m.group(1).split())
    return None


def nparams(proto):
    return 0 if not proto or proto.strip() == "void" else proto.count(",") + 1


def find_def(name):
    """Return (return_type, params) of the driver's definition of <name>, or None."""
    pat = re.compile(r"(?m)^[ \t]*(?:__attribute__\(\([^)]*\)\)\s*)*((?:[\w]+[ \t\*]+)+?)\*?\b%s\s*\(([^;{)]*)\)\s*\{" % re.escape(name))
    for dp, _, fs in os.walk("KernelSU/kernel"):
        for f in fs:
            if f.endswith(".c"):
                m = pat.search(rd(os.path.join(dp, f)))
                if m:
                    ret = " ".join(w for w in m.group(1).split() if w not in ("static", "inline", "noinline"))
                    return ret.strip() or "int", " ".join(m.group(2).split())
    return None


def decl(name, fb_ret, fb_params, expect):
    d = find_def(name)
    if d is None:
        log("WARN", "no driver definition found for %s; using the documented prototype" % name)
        ret, params = fb_ret, fb_params
    else:
        ret, params = d
        if nparams(params) != expect:
            log("WARN", "%s has %d parameters in the driver, expected %d: (%s)" % (name, nparams(params), expect, params))
    return "extern %s %s(%s);\n" % (ret, name, params)


def strip_ksu_blocks(text):
    """Remove '#ifdef CONFIG_KSU...' blocks (keeping a possible #else part)."""
    lines, out, i, removed = text.split("\n"), [], 0, 0
    start = re.compile(r"\s*#\s*(ifdef\s+CONFIG_KSU\w*|if\s+defined\s*\(\s*CONFIG_KSU\w*\s*\)\s*)\s*$")
    while i < len(lines):
        if start.match(lines[i]):
            depth, j, else_idx = 1, i + 1, None
            while j < len(lines) and depth > 0:
                s = lines[j].strip()
                if re.match(r"#\s*(if|ifdef|ifndef)\b", s):
                    depth += 1
                elif re.match(r"#\s*endif\b", s):
                    depth -= 1
                elif depth == 1 and re.match(r"#\s*else\b", s):
                    else_idx = j
                j += 1
            if else_idx is not None:
                out.extend(lines[else_idx + 1:j - 1])
            removed += 1
            i = j
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out), removed


def func_span(src, header_regex):
    """Return (start, end) of the function whose header matches header_regex (end = closing brace)."""
    m = re.search(header_regex, src)
    if not m:
        return None
    brace = src.find("{", m.end())
    if brace < 0:
        return None
    depth, k = 0, brace
    while k < len(src):
        if src[k] == "{":
            depth += 1
        elif src[k] == "}":
            depth -= 1
            if depth == 0:
                return m.start(), k + 1
        k += 1
    return None


def insert_in_func(src, header_regex, anchor_regex, text, where="before", all_matches=False):
    sp = func_span(src, header_regex)
    if not sp:
        return src, False
    body = src[sp[0]:sp[1]]
    m = re.search(anchor_regex, body)
    if not m:
        return src, False
    pos = m.start() if where == "before" else m.end()
    body = body[:pos] + text + body[pos:]
    return src[:sp[0]] + body + src[sp[1]:], True


def insert_before_header(src, header_regex, text):
    m = re.search(header_regex, src)
    if not m:
        return src, False
    return src[:m.start()] + text + src[m.start():], True


def patch_file(path, steps, strip=True):
    if not os.path.exists(path):
        log("WARN", "%s missing" % path)
        return
    src = rd(path)
    if strip:
        src, n = strip_ksu_blocks(src)
        if n:
            log("OK", "%s: removed %d old KSU block(s)" % (path, n))
    for name, fn in steps:
        src, ok = fn(src)
        log("OK" if ok else "WARN", "%s: %s" % (path, name))
    left = [l for l in src.split("\n") if "ksu_" in l and "KSU_MANUAL_HOOK" not in l
            and "extern" not in l and "ksu_handle" not in l and "ksu_init_rc_hook" not in l]
    for l in left[:5]:
        log("WARN", "%s: leftover old KSU line: %s" % (path, l.strip()))
    wr(path, src)


# KSU_HOOK_GUARD=susfs : the driver's Kconfig makes KSU_SUSFS the hook-method choice, so the
# inserted hooks must also be active when only CONFIG_KSU_SUSFS is selected.
if os.environ.get("KSU_HOOK_GUARD") == "susfs":
    H = "#if defined(CONFIG_KSU_MANUAL_HOOK) || defined(CONFIG_KSU_SUSFS)\n"
else:
    H = "#ifdef CONFIG_KSU_MANUAL_HOOK\n"
E = "#endif\n"

# ------------------------------------------------------------------ bakasu
def do_bakasu():
    def exec_steps(src):
        ext = (H + decl("ksu_handle_execveat", "int", "int *fd, struct filename **filename_ptr, void *argv, void *envp, int *flags", 5)
               + E + "\n")
        call = H + "\tksu_handle_execveat((int *)AT_FDCWD, &filename, &argv, &envp, 0);\n" + E
        src, a = insert_before_header(src, r"(?m)^int do_execve\(struct filename \*filename,", "\n" + ext)
        src, b = insert_in_func(src, r"(?m)^int do_execve\(struct filename \*filename,",
                                r"\treturn do_execveat_common\(AT_FDCWD, filename, argv, envp, 0\);", call)
        src, c = insert_in_func(src, r"(?m)^static int compat_do_execve\(struct filename \*filename,",
                                r"\treturn do_execveat_common\(AT_FDCWD, filename, argv, envp, 0\);", call)
        return src, a and b and c

    def open_steps(src):
        ext = (H + decl("ksu_handle_faccessat", "int", "int *dfd, const char __user **filename_user, int *mode, int *flags", 4)
               + E + "\n")
        call = "\n" + H + "\tksu_handle_faccessat(&dfd, &filename, &mode, NULL);\n" + E
        hdr = r"(?m)^SYSCALL_DEFINE3\(faccessat, int, dfd, const char __user \*, filename, int, mode\)"
        src, a = insert_before_header(src, hdr, "\n" + ext)
        src, b = insert_in_func(src, hdr, r"\n\tif \(mode & ~S_IRWXO\)", call)
        return src, a and b

    def stat_steps(src):
        ext = (H + decl("ksu_handle_stat", "int", "int *dfd, const char __user **filename_user, int *flags", 3)
               + decl("ksu_handle_newfstat_ret", "void", "unsigned int *fd, struct stat __user **statbuf_ptr", 2)
               + E + "\n")
        src, a = insert_before_header(src, r"(?m)^#if !defined\(__ARCH_WANT_STAT64\) \|\| defined\(__ARCH_WANT_SYS_NEWFSTATAT\)", "\n" + ext)
        src, b = insert_in_func(src, r"(?m)^SYSCALL_DEFINE4\(newfstatat,", r"\terror = vfs_fstatat\(dfd, filename, &stat, flag\);",
                                H + "\tksu_handle_stat(&dfd, &filename, &flag);\n" + E)
        src, c = insert_in_func(src, r"(?m)^SYSCALL_DEFINE2\(newfstat,", r"\n\treturn error;",
                                "\n" + H + "\tksu_handle_newfstat_ret(&fd, &statbuf);\n" + E)
        return src, a and b and c

    def read_steps(src):
        chk = "KernelSU/kernel/tools/inline_hook_check.mk"
        new_style = os.path.exists(chk) and "check_ksu_hook_incompatible,ksu_init_rc_hook" in rd(chk)
        hdr = r"(?m)^SYSCALL_DEFINE3\(read, unsigned int, fd, char __user \*, buf, size_t, count\)"
        if new_style:
            log("OK", "driver handles init.rc itself: sys_read hook without ksu_init_rc_hook")
            ext = (H + decl("ksu_handle_sys_read", "int", "unsigned int fd, char __user **buf_ptr, size_t *count_ptr", 3)
                   + E + "\n")
            call = H + "\tksu_handle_sys_read(fd, &buf, &count);\n" + E
        else:
            ext = (H + "extern bool ksu_init_rc_hook __read_mostly;\n"
                   + decl("ksu_handle_sys_read", "int", "unsigned int fd, char __user **buf_ptr, size_t *count_ptr", 3)
                   + E + "\n")
            call = H + "\tif (unlikely(ksu_init_rc_hook))\n\t\tksu_handle_sys_read(fd, &buf, &count);\n" + E
        src, a = insert_before_header(src, hdr, "\n" + ext)
        src, b = insert_in_func(src, hdr, r"\tif \(f\.file\) \{", call)
        return src, a and b

    def reboot_steps(src):
        return reboot_patch(src)

    patch_file("fs/exec.c", [("execve hook", exec_steps)])
    patch_file("fs/open.c", [("faccessat hook", open_steps)])
    patch_file("fs/stat.c", [("stat + newfstat ret hooks", stat_steps)])
    patch_file("fs/read_write.c", [("sys_read hook", read_steps)])
    patch_file("kernel/reboot.c", [("sys_reboot hook", reboot_steps)])
    chk2 = "KernelSU/kernel/tools/inline_hook_check.mk"
    inline_sys = os.path.exists(chk2) and "ksu_handle_setresuid" in rd(chk2)
    if inline_sys:
        def setuid_steps(src):
            ext = (H + decl("ksu_handle_setresuid", "int", "uid_t ruid, uid_t euid, uid_t suid", 3) + E + "\n")
            hdr = r"(?m)^SYSCALL_DEFINE3\(setresuid, uid_t, ruid, uid_t, euid, uid_t, suid\)"
            src, a = insert_before_header(src, hdr, ext)
            src, b = insert_in_func(src, hdr, r"\tkruid = make_kuid\(ns, ruid\);",
                                    H + "\tksu_handle_setresuid(ruid, euid, suid);\n" + E + "\n")
            return src, a and b

        def input_steps(src):
            ext = (H + decl("ksu_handle_input_handle_event", "int", "unsigned int *type, unsigned int *code, int *value", 3) + E + "\n")
            hdr = r"(?m)^void input_event\(struct input_dev \*dev,"
            src, a = insert_before_header(src, hdr, ext)
            src, b = insert_in_func(src, hdr, r"\tif \(is_event_supported\(type, dev->evbit, EV_MAX\)\) \{",
                                    H + "\tksu_handle_input_handle_event(&type, &code, &value);\n" + E + "\n")
            return src, a and b

        patch_file("kernel/sys.c", [("setresuid hook", setuid_steps)])
        patch_file("drivers/input/input.c", [("input_event hook", input_steps)])
    else:
        for p in ("kernel/sys.c", "drivers/input/input.c"):
            if os.path.exists(p):
                s, n = strip_ksu_blocks(rd(p))
                if n:
                    wr(p, s)
                    log("OK", "%s: removed %d old KSU block(s) (setuid/input now use the AUTO hooks)" % (p, n))


# ------------------------------------------------------------ sys_reboot hook
def reboot_patch(src):
    if "ksu_handle_sys_reboot" in src:
        return src, True
    proto = find_proto("ksu_handle_sys_reboot")
    if proto is None:
        log("WARN", "driver has no ksu_handle_sys_reboot prototype; using the documented one")
        proto = "int magic1, int magic2, unsigned int cmd, void __user **arg"
    elif nparams(proto) != 4:
        log("WARN", "unexpected ksu_handle_sys_reboot prototype: (%s)" % proto)
    last = proto.split(",")[-1]
    arg_expr = "&arg" if "**" in last else "arg"
    ext = H + "extern int ksu_handle_sys_reboot(%s);\n" % proto + E + "\n"
    hdr = r"(?m)^SYSCALL_DEFINE4\(reboot, int, magic1, int, magic2, unsigned int, cmd,"
    call = H + "\tksu_handle_sys_reboot(magic1, magic2, cmd, %s);\n" % arg_expr + E + "\n"
    src, a = insert_before_header(src, hdr, "\n" + ext)
    src, b = insert_in_func(src, hdr, r"\t/\* We only trust the superuser with rebooting the system\. \*/", call)
    return src, a and b


def do_next():
    # Mint's RKSU hooks use the classic names; KernelSU-Next legacy is built with
    # CONFIG_KSU_MANUAL_HOOK and additionally requires the sys_reboot hook.
    patch_file("kernel/reboot.c", [("sys_reboot hook", reboot_patch)], strip=False)
    print("--- other KSU hooks already present in the source:")
    for p in ("fs/exec.c", "fs/open.c", "fs/stat.c", "fs/read_write.c", "kernel/sys.c",
              "drivers/input/input.c", "security/selinux/hooks.c", "security/commoncap.c"):
        if os.path.exists(p):
            names = sorted(set(re.findall(r"\bksu_\w+", rd(p))))
            print("  %-26s %s" % (p, ", ".join(names) or "-"))


if root in ("bakasu", "resukisu", "sukisu-nova"):
    do_bakasu()
elif root == "kernelsu-next":
    do_next()
else:
    print("nothing to do for root=%s" % root)

print("\nSummary: %d problem(s)" % len(problems))
for p in problems:
    print(" - " + p)
