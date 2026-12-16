#!/usr/bin/env python3
"""适配 Droidspaces SYSVIPC kABI 补丁到已占用 KABI 槽 1/2 的 GKI 内核。

官方 below-kernel-6.12 补丁的 hunk#2 上下文假定 RESERVE(1..3) 空闲；
6.1.145 等内核已用槽 1(saved_state)/2(dmabuf_info)，hunk#2 应用失败。
这里幂等改写为占用空闲槽 3/4/5。
"""
import sys

p = sys.argv[1] if len(sys.argv) > 1 else "include/linux/sched.h"
s = open(p).read()

import re

if re.search(r"ANDROID_KABI_USE\(\d+, struct sysv_sem sysvsem\)", s) or "struct sysv_shm sysvshm" in s:
    print("kABI 已由官方补丁处理，跳过适配")
    sys.exit(0)

# 1) 旧字段改成注释（官方补丁 hunk#1 若已生效则不匹配）
s = s.replace(
    "\tstruct sysv_sem\t\t\tsysvsem;\n\tstruct sysv_shm\t\t\tsysvshm;\n",
    "\t// struct sysv_sem\t\t\tsysvsem;\n\t// struct sysv_shm\t\t\tsysvshm;\n",
    1,
)

old = (
    "\tANDROID_KABI_USE(1, unsigned int saved_state);\n"
    "\tANDROID_KABI_USE(2, struct task_dma_buf_info *dmabuf_info);\n"
    "\tANDROID_KABI_RESERVE(3);\n"
    "\tANDROID_KABI_RESERVE(4);\n"
    "\tANDROID_KABI_RESERVE(5);\n"
)
new = (
    "\tANDROID_KABI_USE(1, unsigned int saved_state);\n"
    "\tANDROID_KABI_USE(2, struct task_dma_buf_info *dmabuf_info);\n"
    "#ifdef CONFIG_SYSVIPC\n"
    "\tANDROID_KABI_USE(3, struct sysv_sem sysvsem);\n"
    "\t_ANDROID_KABI_REPLACE(ANDROID_KABI_RESERVE(4); ANDROID_KABI_RESERVE(5), struct sysv_shm sysvshm);\n"
    "#else\n"
    "\tANDROID_KABI_RESERVE(3);\n"
    "\tANDROID_KABI_RESERVE(4);\n"
    "\tANDROID_KABI_RESERVE(5);\n"
    "#endif\n"
)

if old not in s:
    print("ERROR: 未找到 KABI 锚点", file=sys.stderr)
    sys.exit(1)

s = s.replace(old, new, 1)
open(p, "w").write(s)
print("kABI 适配完成：sysvsem→槽3, sysvshm→槽4/5")
