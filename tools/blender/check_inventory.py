"""Detail inventory (JSON) checker and style-token checker. Asset files are only read, never saved.

Rules and field meanings: core/art/detail-inventory.md (inventory) and core/art/style-tokens.md (tokens).

Usage (options may appear anywhere after the mode; inside Blender put them after `--`):
  python check_inventory.py --lint <inventory.json> [--tokens <style_tokens.py>]
      Format only (no Blender): the 13-category sweep, required fields, auto items have non-empty, supported specs.
      With --tokens it also compares the inventory `materials` {slot: candidate} with the token tables.
  python check_inventory.py --style <params.py> [<params.py> ...] --tokens <style_tokens.py>
      Compares the bevel and spacing numbers in *_params.py with the token tables (no Blender).
      Off-table values FAIL unless listed in STYLE_EXCEPTIONS with a reason and an approval; LEGACY = WARN.
  python blender_agent.py headless --factory-startup --python-exit-code 1 -P check_inventory.py -- \
          <inventory.json> [--fbx] [--root <dir>] [--engine unreal|unity|godot]
      Opens the .blend (default) or every exported file in source.fbx_dir (--fbx: *.fbx, *.glb, *.gltf) and runs
      the auto checks. Exit code 1 when any check FAILs. With --fbx the body frame is gone, so frame=body checks are SKIP;
      --fbx needs --engine, and dims_cm / islands read the export with the engine's export turn undone.

  --tokens  path of the project's style_tokens.py (default: env STYLE_TOKENS).
  --root    directory that `source.blend` / `source.fbx_dir` are relative to (default: current directory).
  --engine  collision naming used by part.collision_min (default: env GAMEDEV_ENGINE):
              unreal  UCX_/UBX_/UCP_/USP_<part>[_NN]
              godot   <part>...-colonly / -convcolonly / -col / -convcol (separator - _ or $, any case);
                      the part itself counts once when it carries -col / -convcol
              unity   <part>_Collider[_NN]  (made into colliders by the project's import post-processor)

Frame: cm, Blender body frame (+X front, Z up, +Y = right when seen from the front, origin = bottom centre of the
body). Engine axes are converted at export time (EXPORT_TURN_Z_DEG); --fbx undoes that turn before comparing.
"""
import ast
import importlib.util
import json
import os
import re
import sys

CM = 0.01
CATEGORIES = [str(i) for i in range(1, 14)]    # core/art/detail-inventory.md category table; extend both together
PRIORITY = {"필수", "권장", "생략가능"}
CONFIDENCE = {"확인됨", "추정", "확인불가"}
ITEM_KEYS = ["id", "region", "category", "description", "shape", "count_layout", "position_size", "depth_order",
             "material", "implementation", "priority", "source", "confidence", "check"]
ENGINES = ("unreal", "unity", "godot")
# Turn about Z (degrees) that engines/<engine>/blender-export.md applies to the root objects at export only:
# unity and godot face -Y, unreal keeps +X. --fbx mode turns the imported geometry back, so sizes and
# positions are compared in the inventory's body frame.
EXPORT_TURN_Z_DEG = {"unreal": 0, "unity": -90, "godot": -90}

SPEC_REQUIRED = {  # supported check types and their required fields; keep in step with detail-inventory.md
    "part": [],
    "boxes": ["frame", "half_cm"],
    "box_empty": ["frame", "box_cm"],
    "depth": ["frame", "front_box_cm", "back_box_cm", "min_delta_cm"],
    # number of separate islands (vertex-connected face groups) in the whole part: the real check for repeats
    "islands": ["expect_count"],
}
PART_CHECKS = ["dims_cm", "origin_cm", "tris_max", "slots", "collision_min", "ucx_min"]   # ucx_min = old name


def to_body_frame(xyz, engine):
    """Undoes the export turn on one point of an exported file. Export -90: (x, y) -> (y, -x)."""
    x, y, z = xyz
    return (-y, x, z) if EXPORT_TURN_Z_DEG[engine] == -90 else (x, y, z)


def extent(points):
    """Axis-aligned size [x, y, z] of a point list."""
    return [max(p[k] for p in points) - min(p[k] for p in points) for k in range(3)]


def parse_args(argv):
    """Returns (positional list, options dict). Flags: --lint, --style, --fbx; values: --tokens, --root, --engine."""
    a = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    pos, opt, i = [], {}, 0
    while i < len(a):
        x = a[i]
        if x in ("--tokens", "--root", "--engine"):
            if i + 1 >= len(a):
                sys.exit(f"ERROR: {x} needs a value")
            opt[x[2:]] = a[i + 1]
            i += 2
        elif x in ("--lint", "--style", "--fbx"):
            opt[x[2:]] = True
            i += 1
        else:
            pos.append(x)
            i += 1
    opt.setdefault("tokens", os.environ.get("STYLE_TOKENS"))
    opt.setdefault("root", os.getcwd())
    opt.setdefault("engine", os.environ.get("GAMEDEV_ENGINE"))
    return pos, opt


def lint(inv):
    """Format check. Returns a list of problems."""
    errs = []
    ids = [it.get("id") for it in inv.get("items", [])]
    for i in {x for x in ids if ids.count(x) > 1}:
        errs.append(f"id 중복: {i}")
    for it in inv.get("items", []):
        for k in ITEM_KEYS:
            if k not in it:
                errs.append(f"{it.get('id')}: 필드 {k} 없음")
        if it.get("priority") not in PRIORITY:
            errs.append(f"{it.get('id')}: priority는 {sorted(PRIORITY)} 중 하나")
        if it.get("confidence") not in CONFIDENCE:
            errs.append(f"{it.get('id')}: confidence는 {sorted(CONFIDENCE)} 중 하나")
        if it.get("priority") == "필수" and it.get("confidence") == "확인불가" and not it.get("unresolved_note"):
            errs.append(f"{it['id']}: 필수인데 확인불가. 모델링 전에 해소하거나 unresolved_note에 진행 사유를 적는다")
        chk = it.get("check", {})
        if chk.get("kind") not in ("auto", "visual"):
            errs.append(f"{it.get('id')}: check.kind는 auto 또는 visual")
        if chk.get("kind") == "auto":
            specs = chk.get("specs")
            if not isinstance(specs, list) or not specs:
                errs.append(f"{it.get('id')}: kind=auto인데 specs가 비어 있다 (검사가 하나도 돌지 않는다)")
            for sp in specs if isinstance(specs, list) else []:
                t = sp.get("type") if isinstance(sp, dict) else None
                if t not in SPEC_REQUIRED:
                    errs.append(f"{it.get('id')}: 알 수 없는 spec type {t!r} (지원: {sorted(SPEC_REQUIRED)})")
                    continue
                if "part" not in sp:
                    errs.append(f"{it.get('id')}/{t}: part 없음")
                for k in SPEC_REQUIRED[t]:
                    if k not in sp:
                        errs.append(f"{it.get('id')}/{t}: 필드 {k} 없음")
                if t == "part" and not any(k in sp for k in PART_CHECKS):
                    errs.append(f"{it.get('id')}/part: {PART_CHECKS} 중 하나는 있어야 검사가 된다")
                if t == "boxes" and not ("centers" in sp or "grid" in sp):
                    errs.append(f"{it.get('id')}/boxes: centers 또는 grid 필요")
        if it.get("priority") == "필수" and chk.get("kind") == "visual" and not chk.get("why_visual"):
            errs.append(f"{it['id']}: 필수 항목이 visual이면 check.why_visual에 수치로 못 잰 이유를 적는다")
    sweep = inv.get("sweep", {})
    for r in inv.get("regions", []):
        row = sweep.get(r)
        if row is None:
            errs.append(f"스윕 누락: 영역 {r}")
            continue
        for c in CATEGORIES:
            v = row.get(c)
            if v is None or v == "" or v == []:
                errs.append(f"스윕 빈칸: {r} 카테고리 {c} (해당 없으면 \"없음\")")
            elif isinstance(v, list):
                for x in v:
                    if x not in ids:
                        errs.append(f"스윕 {r}/{c}: 없는 id {x}")
            elif not str(v).startswith("없음"):
                errs.append(f"스윕 {r}/{c}: id 목록 또는 \"없음\"(뒤에 사유 가능)이어야 한다")
    return errs


# ---------------------------------------------------------------------------------------------- style tokens
# Rules: core/art/style-tokens.md. Values: the project's style_tokens.py (--tokens). No Blender needed.
# New props: off-table bevel/spacing values and off-list material candidates FAIL (pass with STYLE_EXCEPTIONS).
# Props with LEGACY = True (or listed in LEGACY_PROPS): the same findings are WARN until pass 2 is done.
def load_tokens(path):
    if not path:
        sys.exit("ERROR: style tokens path missing; pass --tokens <style_tokens.py> or set env STYLE_TOKENS")
    if not os.path.isfile(path):
        sys.exit(f"ERROR: style tokens file not found: {path}")
    spec = importlib.util.spec_from_file_location("style_tokens", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _collect_values(node, name, out):
    """Collects (value name, number, line) from module-level values. Dict values use name.key; tuples/lists the parent name."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        out.append((name, float(node.value), node.lineno))
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant):
        out.append((name, -float(node.operand.value), node.lineno))
    elif isinstance(node, (ast.Tuple, ast.List)):
        for e in node.elts:
            _collect_values(e, name, out)
    elif isinstance(node, ast.Dict):
        for k, v in zip(node.keys, node.values):
            if isinstance(k, ast.Constant) and isinstance(k.value, str):
                _collect_values(v, f"{name}.{k.value}", out)
            else:
                _collect_values(v, name, out)
    elif isinstance(node, ast.Call):
        for kw in node.keywords:
            if kw.arg:
                _collect_values(kw.value, f"{name}.{kw.arg}", out)
    elif isinstance(node, ast.IfExp):                                  # A if cond else B
        _collect_values(node.body, name, out)
        _collect_values(node.orelse, name, out)
    elif isinstance(node, ast.Subscript) and isinstance(node.value, ast.Dict):   # {"r2": 2.5, ...}[_BASE]
        for v in node.value.values:
            _collect_values(v, name, out)


def style_params(path, tk):
    """Compares bevel and spacing numbers of one *_params.py with the tables. Returns [(status, name, line, msg)]."""
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), path)
    vals, exc, legacy = [], {}, False
    for st in tree.body:
        if not (isinstance(st, ast.Assign) and len(st.targets) == 1):
            continue
        tg = st.targets[0]
        if isinstance(tg, ast.Tuple) and isinstance(st.value, ast.Tuple) and len(tg.elts) == len(st.value.elts):
            for t1, v1 in zip(tg.elts, st.value.elts):      # A, B = 1.0, 2.0
                if isinstance(t1, ast.Name):
                    _collect_values(v1, t1.id, vals)
            continue
        if not isinstance(tg, ast.Name):
            continue
        nm = tg.id
        if nm == "STYLE_EXCEPTIONS":
            exc = ast.literal_eval(st.value)
        elif nm == "LEGACY":
            legacy = bool(ast.literal_eval(st.value))
        else:
            _collect_values(st.value, nm, vals)
    tables = {"bevel": {v for v in tk.BEVEL.values() if v is not None},
              "spacing": {v for v in tk.GAP.values() if v is not None}}
    res, used = [], set()
    for rule, table in tables.items():
        if not table:
            res.append(("FAIL", rule, 0, f"style_tokens 의 {rule} 표가 비어 있다 (값을 정하기 전에는 2차 패스를 못 한다)"))
    bad_status = "WARN" if legacy or os.path.basename(path) in tk.LEGACY_PROPS else "FAIL"
    for key, (rule, reason, approved) in exc.items():
        if rule not in tk.EXCEPTION_RULES or not str(reason).strip() or not str(approved).strip():
            res.append(("FAIL", key, 0, f"예외 형식 오류: ({rule!r}, 이유, 승인) 모두 필요, 규칙은 {tk.EXCEPTION_RULES}"))
    for name, v, line in vals:
        parts = [p for p in re.split(r"[^a-z0-9]+", name.lower()) if p]          # whole name (dicts: name.key)
        leaf = [p for p in re.split(r"[^a-z0-9]+", name.split(".")[-1].lower()) if p]   # last key
        if not parts or set(parts) & tk.NON_SHAPE_WORDS:
            continue
        if any(p in tk.BEVEL_NAME_PARTS for p in leaf) and not (
                set(parts) & tk.ROUND_PART_WORDS and not set(leaf) & {"bevel", "chamfer", "edge", "fillet", "corner"}):
            rule = "bevel"
        elif any(p in tk.SPACING_NAME_PARTS for p in parts) or (tuple(leaf[-1:]) in tk.SPACING_NAME_SUFFIXES and leaf[0] != "r"):
            rule = "spacing"
        else:
            continue
        if rule == "spacing" and v == 0:
            continue
        table = tables[rule]
        on_table = any(abs(v - t) < 1e-6 for t in table)
        key = name if name in exc else None
        if key:
            used.add(key)
        if on_table:
            if key:
                res.append(("WARN", name, line, f"{v:g}는 이미 표 안이라 예외가 필요 없다"))
        elif key and exc[key][0] == rule:
            res.append(("PASS", name, line, f"{v:g} {rule} 예외: {exc[key][1]}"))
        else:
            res.append((bad_status, name, line, f"{v:g}는 {rule} 표 {sorted(table)} 밖"))
    for key in exc:
        if key not in used and not any(key == n for n, _, _ in vals):
            res.append(("WARN", key, 0, "예외 이름이 params 에 없다"))
    return res


def style_inventory(inv, path, tk):
    """Compares inventory materials {slot: candidate} with the tables (skipped when absent)."""
    res = []
    bad = "WARN" if inv.get("style_legacy") or os.path.basename(path) in tk.LEGACY_PROPS else "FAIL"
    exc = inv.get("style_exceptions", {})
    for slot, cand in inv.get("materials", {}).items():
        if slot in tk.NAMED_SLOT_EXCEPTIONS:
            continue
        if slot not in tk.SLOTS:
            res.append((bad, slot, f"칸 이름이 SLOTS 목록 {tk.SLOTS} 밖"))
        elif cand not in tk.MATERIAL_CANDIDATES.get(slot, {}) and slot not in exc:
            res.append((bad, slot, f"후보 {cand!r}가 목록 {sorted(tk.MATERIAL_CANDIDATES.get(slot, {}))} 밖"))
    return res


# ---------------------------------------------------------------------------------------------- collision names
def collision_count(part_name, names, engine):
    """Counts collision helpers for one part under the engine's naming rule (see module docstring)."""
    if engine == "unreal":
        pat = re.compile(r"^(UCX|UBX|UCP|USP)_" + re.escape(part_name) + r"(_\d+)?$")
        return sum(1 for n in names if pat.match(n))
    if engine == "unity":
        pat = re.compile(r"^" + re.escape(part_name) + r"_Collider(_\d+)?$")
        return sum(1 for n in names if pat.match(n))
    if engine == "godot":
        suf = re.compile(r"[-_$](colonly|convcolonly|col|convcol)$", re.IGNORECASE)
        own = 1 if re.search(r"[-_$](col|convcol)$", part_name, re.IGNORECASE) else 0
        return own + sum(1 for n in names
                         if n != part_name and n.lower().startswith(part_name.lower()) and suf.search(n))
    raise ValueError(engine)


# ---------------------------------------------------------------------------------------------- Blender side
def run_blender(inv, use_fbx, root, engine):
    import bpy

    src = inv["source"]
    if use_fbx:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        d = os.path.join(root, src["fbx_dir"])
        for f in sorted(os.listdir(d)):
            p = os.path.join(d, f)
            if f.lower().endswith(".fbx"):
                bpy.ops.import_scene.fbx(filepath=p)
            elif f.lower().endswith((".glb", ".gltf")):
                bpy.ops.import_scene.gltf(filepath=p)
    else:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(root, src["blend"]))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    tol = inv.get("tolerance", {})
    pos_tol = tol.get("pos_cm", 0.5)
    dim_tol = tol.get("dim_cm", 1.0)
    obs = bpy.data.objects
    results = []

    def add(item_id, name, status, msg):
        results.append({"id": item_id, "check": name, "status": status, "msg": msg})

    def mname(m):
        # importing several exported files into one scene adds .001 to shared material names
        return re.sub(r"\.\d{3}$", "", m.name)

    def tri_count(ob):
        m = ob.evaluated_get(dg).to_mesh()
        m.calc_loop_triangles()
        n = len(m.loop_triangles)
        ob.evaluated_get(dg).to_mesh_clear()
        return n

    def body(p):
        """Exported files: undo the export turn, so a point reads in the inventory's body frame."""
        return to_body_frame(p, engine) if use_fbx else p

    def body_size(ob):
        """[x, y, z] size in cm. Exported files: from world vertices with the export turn undone. ob.dimensions
        is wrong there: it keeps the turn (glTF reads X and Y swapped) and is in object axes (an FBX re-import
        puts a 90-degree X rotation on each object, so it reads [width, height, depth])."""
        if not use_fbx:
            return [v / CM for v in ob.dimensions]
        m = ob.evaluated_get(dg).to_mesh()
        pts = [body(ob.matrix_world @ v.co / CM) for v in m.vertices]
        ob.evaluated_get(dg).to_mesh_clear()
        return extent(pts)

    def face_centres(ob):
        """[(body-frame centre in cm, material slot name)]"""
        m = ob.evaluated_get(dg).to_mesh()
        out = []
        for p in m.polygons:
            c = ob.matrix_world @ p.center / CM
            mat = ob.material_slots[p.material_index].material if ob.material_slots else None
            out.append((c, mname(mat) if mat else ""))
        ob.evaluated_get(dg).to_mesh_clear()
        return out

    def in_box(c, lo, hi):
        return all(lo[k] <= c[k] <= hi[k] for k in range(3))

    def box_of(center, half):
        return [center[k] - half[k] for k in range(3)], [center[k] + half[k] for k in range(3)]

    def count(ob, lo, hi, mat=None):
        return sum(1 for c, m in face_centres(ob) if in_box(c, lo, hi) and (mat is None or m == mat))

    def centres_of(spec):
        if "centers" in spec:
            return spec["centers"]
        g = spec["grid"]
        import itertools
        return [[g["start"][k] + g["pitch"][k] * idx[k] for k in range(3)]
                for idx in itertools.product(*[range(n) for n in g["count"]])]

    for it in inv["items"]:
        chk = it["check"]
        if chk["kind"] != "auto":
            add(it["id"], "visual", "VISUAL", chk.get("how", ""))
            continue
        for sp in chk["specs"]:
            t = sp["type"]
            if sp.get("frame") == "body" and use_fbx:
                add(it["id"], t, "SKIP", "내보낸 파일(FBX/glTF)에는 몸체 기준 좌표가 없음")
                continue
            ob = obs.get(sp["part"])
            if ob is None:
                add(it["id"], t, "FAIL", f"부품 {sp['part']} 없음")
                continue
            if t == "part":
                msgs = []
                if "dims_cm" in sp:
                    dims = [round(v, 2) for v in body_size(ob)]
                    if any(abs(a - b) > sp.get("tol_cm", dim_tol) for a, b in zip(dims, sp["dims_cm"])):
                        msgs.append(f"크기 {dims} (기대 {sp['dims_cm']})")
                if "origin_cm" in sp and not use_fbx:
                    o = [round(v / CM, 2) for v in ob.matrix_world.translation]
                    if any(abs(a - b) > pos_tol for a, b in zip(o, sp["origin_cm"])):
                        msgs.append(f"원점 {o} (기대 {sp['origin_cm']})")
                if "tris_max" in sp and tri_count(ob) > sp["tris_max"]:
                    msgs.append(f"삼각형 {tri_count(ob)} > {sp['tris_max']}")
                if "slots" in sp:
                    s = [mname(m) for m in ob.data.materials]
                    if s != sp["slots"]:
                        msgs.append(f"재질 칸 {s} (기대 {sp['slots']})")
                need = sp.get("collision_min", sp.get("ucx_min"))
                if need is not None:
                    if engine not in ENGINES:
                        msgs.append(f"collision_min 검사에는 --engine {'|'.join(ENGINES)} 가 필요")
                    else:
                        n = collision_count(ob.name, [o.name for o in obs], engine)
                        if n < need:
                            msgs.append(f"충돌 {engine} {n} < {need}")
                if not use_fbx and (any(abs(v - 1) > 1e-4 for v in ob.scale) or
                                    any(abs(v) > 1e-4 for v in ob.rotation_euler)):
                    msgs.append(f"변환 미적용 scale={tuple(round(v, 4) for v in ob.scale)} "
                                f"rot={tuple(round(v, 4) for v in ob.rotation_euler)}")
                add(it["id"], t, "FAIL" if msgs else "PASS", "; ".join(msgs) or f"{ob.name} 확인")
            elif t == "boxes":
                half = sp["half_cm"]
                bad = []
                cs = centres_of(sp)
                for c in cs:
                    lo, hi = box_of(c, half)
                    n = count(ob, lo, hi, sp.get("material"))
                    if n < sp.get("min_faces", 1) or n > sp.get("max_faces", 10 ** 9):
                        bad.append(f"{[round(v, 1) for v in c]}: 면 {n}")
                if len(cs) != sp.get("expect_count", len(cs)):
                    bad.append(f"개수 {len(cs)} (인벤토리 count {sp['expect_count']})")
                add(it["id"], t, "FAIL" if bad else "PASS", "; ".join(bad) or f"{len(cs)}곳 모두 통과")
            elif t == "box_empty":
                lo, hi = sp["box_cm"]
                n = count(ob, lo, hi)
                add(it["id"], t, "PASS" if n == 0 else "FAIL", f"상자 안 면 {n}")
            elif t == "islands":
                m = ob.evaluated_get(dg).to_mesh()
                parent = list(range(len(m.vertices)))

                def find(x):
                    while parent[x] != x:
                        parent[x] = parent[parent[x]]
                        x = parent[x]
                    return x
                for p in m.polygons:
                    vs = list(p.vertices)
                    for v in vs[1:]:
                        parent[find(v)] = find(vs[0])
                if use_fbx:
                    # glTF splits vertices at sharp normals and UV seams; weld coincident positions back together
                    seen = {}
                    for v in m.vertices:
                        k = tuple(round(c, 5) for c in v.co)
                        if k in seen:
                            parent[find(v.index)] = find(seen[k])
                        else:
                            seen[k] = v.index
                groups = {}
                for v in m.vertices:
                    groups.setdefault(find(v.index), []).append(body(ob.matrix_world @ v.co / CM))
                ob.evaluated_get(dg).to_mesh_clear()
                ax = sp.get("axis", 2)
                cs = sorted(sum(c[ax] for c in g) / len(g) for g in groups.values())
                bad = []
                if len(cs) != sp["expect_count"]:
                    bad.append(f"덩어리 {len(cs)}개 (기대 {sp['expect_count']})")
                if "pitch_cm" in sp and len(cs) > 1:
                    steps = [b - a for a, b in zip(cs, cs[1:])]
                    if any(abs(s - sp["pitch_cm"]) > sp.get("pitch_tol_cm", 0.3) for s in steps):
                        bad.append(f"간격 {[round(s, 2) for s in steps]} (기대 {sp['pitch_cm']})")
                add(it["id"], t, "FAIL" if bad else "PASS", "; ".join(bad) or f"덩어리 {len(cs)}개, 간격 통과")
            elif t == "depth":
                def front(box, mat):
                    xs = [c[0] for c, m in face_centres(ob) if in_box(c, *box) and (mat is None or m == mat)]
                    return max(xs) if xs else None
                a, b = front(sp["front_box_cm"], sp.get("front_material")), front(sp["back_box_cm"], sp.get("back_material"))
                if a is None or b is None:
                    add(it["id"], t, "FAIL", f"상자에 면 없음 (앞 {a}, 뒤 {b})")
                else:
                    ok = a - b >= sp["min_delta_cm"]
                    add(it["id"], t, "PASS" if ok else "FAIL", f"앞 X {a:.2f} - 뒤 X {b:.2f} = {a - b:.2f} (최소 {sp['min_delta_cm']})")

    # whole-asset budget and material rules (every asset, when the inventory has `budget`)
    pobs = [obs[n] for n in inv.get("parts", []) if n in obs]
    bud = inv.get("budget", {})
    if pobs and bud:
        tris = sum(tri_count(o) for o in pobs)
        calls = sum(len(o.data.materials) for o in pobs)
        add("BUDGET", "tris", "PASS" if tris <= bud["tris_max"] else "FAIL", f"삼각형 합계 {tris} (최대 {bud['tris_max']})")
        add("BUDGET", "draw_calls", "PASS" if calls <= bud["draw_calls_max"] else "FAIL",
            f"그리기 호출(재질 칸 합) {calls} (최대 {bud['draw_calls_max']})")
    allowed = set(inv.get("allowed_slots", []))
    for o in pobs:
        extra = [mname(m) for m in o.data.materials if mname(m) not in allowed] if allowed else []
        add("MATERIAL", f"slots:{o.name}", "FAIL" if extra else "PASS", f"허용 목록 밖 재질 칸 {extra}" if extra else "재질 칸 이름 통과")
        if not use_fbx:
            for m in o.data.materials:
                # by type, never by display name: a localized UI translates node names (blender-lessons.md)
                bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.node_tree else None
                if bsdf is None or bsdf.inputs["Metallic"].is_linked:
                    continue
                v = bsdf.inputs["Metallic"].default_value
                if 0.05 < v < 0.95 and m.name not in inv.get("metallic_mid_ok", []):
                    add("MATERIAL", f"metallic:{m.name}", "FAIL", f"Metallic {v:.2f} (0 또는 1이어야 함, 예외는 metallic_mid_ok)")
    return results


def main():
    pos, opt = parse_args(sys.argv)
    if opt.get("style"):
        if not pos:
            sys.exit("ERROR: --style needs at least one *_params.py")
        tk = load_tokens(opt["tokens"])
        fails = 0
        for path in pos:
            cnt = {}
            for s, name, line, msg in style_params(path, tk):
                cnt[s] = cnt.get(s, 0) + 1
                if s != "PASS":
                    print(f"[{s:4}] {os.path.basename(path)}:{line} {name}: {msg}")
            print(f"STYLE {os.path.basename(path)} {cnt}")
            fails += cnt.get("FAIL", 0)
        sys.exit(1 if fails else 0)
    if not pos:
        sys.exit("ERROR: inventory.json missing (see the usage at the top of this file)")
    path = pos[0]
    with open(path, encoding="utf-8") as f:
        inv = json.load(f)
    if opt.get("lint"):
        errs = lint(inv)
        print("LINT", "통과" if not errs else f"실패 {len(errs)}건")
        for e in errs:
            print("  -", e)
        sres = []
        if inv.get("materials"):
            if opt["tokens"]:
                sres = style_inventory(inv, path, load_tokens(opt["tokens"]))
            else:
                print("  [WARN] materials 가 있지만 --tokens 가 없어 재질 후보 대조를 건너뜀")
        for s, slot, msg in sres:
            print(f"  [{s}] 재질 {slot}: {msg}")
        sys.exit(1 if errs or any(s == "FAIL" for s, _, _ in sres) else 0)
    errs = lint(inv)
    if errs:
        print("LINT 실패:", *errs, sep="\n  - ")
        sys.exit(1)
    if opt.get("fbx") and opt["engine"] not in ENGINES:
        sys.exit(f"ERROR: --fbx needs --engine {'|'.join(ENGINES)} (or env GAMEDEV_ENGINE): the export turn differs")
    res = run_blender(inv, bool(opt.get("fbx")), opt["root"], opt["engine"])
    for r in res:
        print(f"[{r['status']:6}] {r['id']:22} {r['check']:10} {r['msg']}")
    cnt = {}
    for r in res:
        cnt[r["status"]] = cnt.get(r["status"], 0) + 1
    print("합계", cnt, "(VISUAL = 사람 눈 검사 대상, SKIP = 이 모드에서 못 잼)")
    sys.exit(1 if cnt.get("FAIL") else 0)


if __name__ == "__main__":
    main()
