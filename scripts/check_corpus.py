#!/usr/bin/env python3
"""对 105 个真实动作跑回归，确认校验规则没有和真实世界脱节。

语料：tests/real-actions.json.gz —— 来自 getquicker.net 动作库的 105 个动作快照
（来源：QuickerOrg/docs.getquicker.net 的 data/step-render/examples，已转成 1.x 动作定义形态）。

用法:
  python3 check_corpus.py                # 默认按 1.x 目录校验
  python3 check_corpus.py --v2           # 按 2.x 目录校验（预期大量失败：语料是 1.x 时代）
  python3 check_corpus.py --quiet        # 只打统计
  语料 = 105 个库动作 + 1 个 507 步的真实大动作（tests/real-action-big.json.gz）

判定：1.x 下应当 **0 error**。出现 error 说明校验规则比真实动作更严 —— 要么规则错了，
要么语料里真有客户端不接受的东西，先看具体消息再改。
"""
from __future__ import annotations
import sys as _sys
try:
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import argparse
import collections
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import validate as V  # noqa: E402

CORPUS = os.path.join(ROOT, "tests", "real-actions.json.gz")
BIG = os.path.join(ROOT, "tests", "real-action-big.json.gz")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--v2", action="store_true", help="按 2.x 目录校验（预期大量失败）")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--show", type=int, default=5, help="最多列出几个失败动作")
    args = ap.parse_args(argv)

    with gzip.open(CORPUS, "rt", encoding="utf-8") as fh:
        data = json.load(fh)
    actions = data["actions"]
    if os.path.exists(BIG):
        with gzip.open(BIG, "rt", encoding="utf-8") as fh:
            big = json.load(fh)
        actions = actions + [{"title": big["action"].get("title", "big-action"),
                              "payload": big["action"]["payload"]}]
    v1 = not args.v2
    catalog = V.load_catalog(v1)

    passed, failed = 0, []
    reason = collections.Counter()
    for item in actions:
        doc = item["payload"]
        if not v1:
            doc = {"OperationType": "xAction", "Presentation": {"Title": item.get("title", "")},
                   "OperationPayload": dict(doc, PayloadType="xAction")}
        errors, warnings, _info = V.validate(doc, catalog, v1, strict=args.strict)
        if errors:
            failed.append((item.get("title", "?"), errors))
            for e in errors:
                key = e.split(":")[-1].strip()[:80]
                reason[key] += 1
        else:
            passed += 1

    edition = "1.x" if v1 else "2.x"
    print(f"语料：{len(actions)} 个真实动作 | 目录：{edition}")
    print(f"通过：{passed}　失败：{len(failed)}")
    if failed and not args.quiet:
        print("\n失败明细（前 %d 个）：" % min(args.show, len(failed)))
        for title, errors in failed[: args.show]:
            print(f"\n■ {title}（{len(errors)} error）")
            for e in errors[:4]:
                print("   " + e[:160])
        print("\n错误归类（截尾）：")
        for k, n in reason.most_common(8):
            print(f"  {n:3d}  {k}")
    if v1:
        print("\n提示：1.x 下预期 0 error。若新增 error，先确认是规则收紧了还是真实动作里确有"
              "客户端不接受的写法（DocLite 漏项见 data/v1-observed.json）。")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
