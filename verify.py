"""离线核验仓内或已安装的审查启发式，使用 Python 3.9+ 标准库。"""

import argparse
import hashlib
import json
from pathlib import Path
import posixpath
import re
import stat


ROOT = Path(__file__).resolve().parent
NAME = "review-heuristics"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 存在重复键")
    return obj


def read_tree(folder):
    rows, files = [], {}

    def visit(directory):
        require(stat.S_ISDIR(directory.lstat().st_mode), f"需要实体目录 {directory}")
        for path in directory.iterdir():
            key = path.relative_to(folder).as_posix()
            info = path.lstat()
            if stat.S_ISDIR(info.st_mode):
                rows.append([key, "d"])
                visit(path)
                continue
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and
                    not info.st_mode & 0o111, f"需要独立、不可执行的普通文件 {key}")
            files[key] = path.read_bytes()
            rows.append([key, "f", digest(files[key])])

    visit(folder)
    raw = json.dumps(sorted(rows), ensure_ascii=False, separators=(",", ":")).encode()
    return files, digest(raw)


def check_links(files):
    pending, seen, count = ["SKILL.md"], set(), 0
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        seen.add(name)
        text = files[name].decode("utf-8")
        links = re.findall(r"\[[^\]\n]+\]\(([^()\n]+)\)", text)
        require(len(links) == text.count("]("), f"链接格式异常 {name}")
        for link in links:
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), link))
            require(target in files, f"相对链接失效 {name} → {link}")
            pending.append(target)
            count += 1
    require(seen == files.keys() - {"agents/openai.yaml"}, "有文件无法从入口到达")
    return count


def check_orders(text):
    shops = re.findall(r"^\| (\S+店) \| ([\d、]+) \|$", text, re.M)
    amounts = [int(n) for _, row in shops for n in row.split("、")]
    require(len(shops) == len({name for name, _ in shops}) == 6 and len(amounts) == 22,
            "示例门店或订单数量异常")
    totals = re.findall(r"^\| [^|]+ \| (\d+) \| (\d+) \| ([\d,]+) \|$", text, re.M)
    require(sorted(int(t) for t, _, _ in totals) == [200, 300, 500], "示例门槛异常")
    for threshold, n, total in totals:
        hits = [v for v in amounts if v > int(threshold)]
        require((len(hits), sum(hits)) == (int(n), int(total.replace(",", ""))),
                f"门槛 {threshold} 的订单统计不符")


def verify(folder, expected=None):
    data = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"), object_pairs_hook=unique)
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    files, tree = read_tree(folder)
    require(data["tree_algorithm"] == "sha256-sorted-json-rows-v1", "目录摘要算法不兼容")
    require(files.keys() == data["files"].keys(), "文件缺失或有清单外文件")
    for key, raw in files.items():
        require(data["files"][key] == {"sha256": digest(raw), "bytes": len(raw)},
                f"文件内容改变 {key}")
    require(tree == data["tree_sha256"], "目录与公开清单不一致")
    require(expected is None or tree == expected, "目录与指定的可信摘要不同")
    identity = json.loads(files["identity.json"].decode(), object_pairs_hook=unique)
    for key, value in dict(name=NAME, version=version, contract_version="v1",
                           entry=NAME + "/SKILL.md").items():
        require(identity[key] == data[key] == value, f"包身份不符 {key}")
    require(identity["tree_digest"]["algorithm"] == data["tree_algorithm"], "包内算法不符")
    require(files["SKILL.md"].startswith(f"---\nname: {NAME}\n".encode()), "调用名不符")
    links = check_links(files)
    check_orders(files["references/examples/q01.md"].decode())
    print(f"已核对 {NAME} {version} 的 {len(files)} 个文件、{links} 个相对链接和 22 笔订单。")
    print(f"目录 SHA-256 {tree}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill-dir", type=Path, default=ROOT / NAME, help="要检查的技能目录")
    parser.add_argument("--expect-tree-sha256", help="另行确认的可信目录摘要")
    args = parser.parse_args()
    try:
        verify(args.skill_dir, args.expect_tree_sha256)
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as error:
        raise SystemExit(f"核验未通过。{error}")
