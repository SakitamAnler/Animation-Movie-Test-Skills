"""Read the actual PSD structure without rasterizing layers or altering the source."""
from collections import Counter
from pathlib import Path
import shutil
import tempfile

from common import add_scripts, load, save, sha

LABELS = {
    "manifest": "同源图层清单", "composite": "默认闭嘴合成图", "edges": "边缘回读记录", "qc": "分层检查报告",
}
ROLES = {
    "脸": ("face_base",), "前发": ("front_hair",), "后发": ("back_hair",),
    "眼白": ("eye_white_L", "eye_white_R"), "虹膜": ("iris_L", "iris_R"),
    "闭眼": ("eye_closed_L", "eye_closed_R"), "嘴部": ("mouth_closed", "mouth_inner", "mouth_mask"),
}


def paths(source):
    root, name = source.parent, source.stem
    return dict(manifest=root / f"layers_manifest_{name}.json",
                composite=root / f"{name}_closed_mouth_composite.png",
                edges=root / "edges/report.json", qc=root / "qc/qc_report.json")


def inspect_psd(job, j):
    from PIL import Image
    from psd_tools import PSDImage
    source = Path(j["source"]["path"])
    copy = job / "raw/avatar.psd"
    if sha(copy) != j["source"]["sha256"]:
        raise ValueError("raw/avatar.psd 与入库记录不一致，先保留旧版再检查来源。")
    psd = PSDImage.open(copy)
    rows = []
    def walk(group, parents):
        for item in group:
            rows.append(dict(name=item.name, parents=parents, kind=item.kind, bbox=list(item.bbox),
                             visible=item.visible, group=item.is_group(), has_mask=item.has_mask(),
                             blend=item.blend_mode.name))
            if item.is_group():
                walk(item, [*parents, item.name])
    walk(psd, [])
    canvas = list(psd.size)
    notes, sidecars, counts = [], paths(source), Counter()
    if psd.depth != 8 or psd.color_mode.name != "RGB":
        notes.append("请在副本中核对 RGB 和 8 位通道转换，保留高位深原件。")
    if len(rows) < 2:
        notes.append("文件没有可直接拆用的独立图层。先确认有无原始分层，只有合成图时按立绘路线处理。")
    special = [r["name"] for r in rows if r["kind"] != "pixel" or r["has_mask"] or r["blend"] != "NORMAL"]
    if special:
        notes.append("含组、蒙版、非像素层或特殊混合，需在副本中逐层核对。")
    missing = [name for name, file in sidecars.items() if not file.is_file()]
    if missing:
        notes.append("待补 " + "、".join(LABELS[n] for n in missing) + "。")
    if "manifest" not in missing:
        manifest = load(sidecars["manifest"])
        declared = manifest.get("layers", [])
        counts.update(row.get("role", "未标注") for row in declared)
        if manifest.get("canvas") != canvas or [item.get("name") for item in declared] != [row["name"] for row in rows]:
            notes.append("清单画布或图层顺序与 PSD 不符，需重新核对。")
        if any(it.get("visible_default") != row["visible"] for it, row in zip(declared, rows)):
            notes.append("图层默认显隐与清单不一致。")
        if not manifest.get("meta", {}).get("edge_stage"):
            notes.append("清单缺少标准边缘处理记录。区分自定义绑定与未精修源，不能直接跳过检查。")
    if "composite" not in missing:
        with Image.open(sidecars["composite"]) as im:
            if list(im.size) != canvas:
                notes.append("合成图尺寸与 PSD 画布不同。")
            im.verify()
    if "edges" not in missing:
        edges = load(sidecars["edges"])
        if not edges.get("roundtrip") or edges.get("psd_sha256") != j["source"]["sha256"]:
            notes.append("边缘报告未通过或属于另一版 PSD。")
    if "qc" not in missing:
        qc = load(sidecars["qc"])
        if not qc.get("pass") or qc.get("all_errors") or qc.get("canvas") != canvas or qc.get("layer_count") != len(rows):
            notes.append("质检记录未通过或图层数、画布不对应。")
    return dict(psd_sha256=j["source"]["sha256"], canvas=canvas, layer_count=len(rows),
                depth=psd.depth, mode=psd.color_mode.name, layers=rows, special=special,
                manifest_role_counts=dict(counts),
                suggested_review={k:[n for n in names if not counts[n]] for k,names in ROLES.items()} if counts else {},
                sidecars={n:sha(p) for n,p in sidecars.items() if n not in missing},
                missing=missing, issues=notes, can_stage=not notes,
                note="未声明的角色标签仅用于提示复核，无法仅按层名断定缺画。仍需检查实际合成、揭底与手发遮挡。")


def stage_existing(job, j, data, easy, master):
    from PIL import Image
    report = job / "raw/inventory.json"
    if not report.is_file() or load(report) != data:
        raise ValueError("请先运行 inventory 复查本版图层和清单。")
    if not data["can_stage"]:
        raise ValueError("当前 PSD 不能作为已精修的标准包接入。" + " ".join(data["issues"]))
    dest = job / "p1"
    if dest.exists():
        raise ValueError("p1 已存在，请保留旧版，在新版本中接入。")
    source = Path(j["source"]["path"])
    files = paths(source)
    add_scripts("easy", easy)
    from psd_packager import read_psd_layers, validate_manifest
    layers, canvas = read_psd_layers(str(job / "raw/avatar.psd"))
    errors = validate_manifest(load(files["manifest"]), layers)
    if list(canvas) != data["canvas"] or errors:
        raise ValueError(f"上游清单验证未通过 {errors[:6]}")
    if not master:
        candidate = source.parent / "work/orig_normalized.png"
        if candidate.is_file():
            master = candidate
    with tempfile.TemporaryDirectory(dir=job, prefix="psd-") as tmp:
        stage = Path(tmp) / "p1"
        stage.mkdir()
        shutil.copyfile(job / "raw/avatar.psd", stage / "avatar.psd")
        if sha(stage / "avatar.psd") != data["psd_sha256"]:
            raise ValueError("复制的 PSD 与原件不一致。")
        for k, target in paths(stage / "avatar.psd").items():
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(files[k], target)
            if sha(target) != data["sidecars"][k]:
                raise ValueError("图层清单或质检记录在复制期间发生变化。")
        if master:
            with Image.open(master) as im:
                if im.format != "PNG" or list(im.size) != data["canvas"]:
                    raise ValueError("--master 需为同画布的原始 PNG。不能用缩略图。")
            (stage / "work").mkdir()
            shutil.copyfile(master, stage / "work/orig_normalized.png")
        stage.rename(dest)
    print("已在独立 p1 目录接入，保留原始文件。继续检查发片、撤层与合成。")
    if not master:
        print("撤层对照仍需同源母图。核对后提供 p1/work/orig_normalized.png。")


def run_psd_step(a, j, job):
    report = job / "raw/inventory.json"
    if not a.execute:
        print(f"预览 {a.action} · {report}，确认后加 --execute。")
        return
    data = inspect_psd(job, j)
    if a.action == "inventory":
        save(report, data)
        w,h = data["canvas"]
        print(f"PSD {w} × {h}，共 {data['layer_count']} 层（含组）。")
        for note in data["issues"]:
            print(note)
        if data["can_stage"]:
            print("发现同源清单和检查文件。可用 adopt 接入，再做实际图层审查。")
        print(report)
        return
    stage_existing(job, j, data, a.easy, a.master)
