"""生成三张 UML 设计图的 SVG：用例图、类图、状态图。

输出到同目录（docs/design/）下的 uml-usecase.svg / uml-class.svg / uml-state.svg，
再用浏览器按 2 倍分辨率导出同名 PNG。
作者：李其蔓 2024214355（班级号 13002403）
运行：python docs/design/render_uml.py
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent
FONT = "'Microsoft YaHei', 'PingFang SC', 'Segoe UI', sans-serif"
INK = "#1c2a27"
TEAL = "#0f766e"
TEAL_DARK = "#0b5c56"
TEAL_WASH = "#e6f2f0"
AMBER = "#b45309"
AMBER_WASH = "#fdf1df"
PAPER = "#f6f5ee"
LINE = "#8aa19c"

DEFS = f"""
  <defs>
    <marker id="openArrow" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="11" markerHeight="11" orient="auto-start-reverse">
      <path d="M1,1 L11,6 L1,11" fill="none" stroke="{TEAL_DARK}" stroke-width="1.6"/>
    </marker>
    <marker id="fillArrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto">
      <path d="M0,0 L10,5 L0,10 Z" fill="{INK}"/>
    </marker>
    <marker id="ghostArrow" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="11" markerHeight="11" orient="auto">
      <path d="M1,1 L11,6 L1,11" fill="none" stroke="{LINE}" stroke-width="1.4"/>
    </marker>
    <marker id="genArrow" viewBox="0 0 16 16" refX="15" refY="8" markerWidth="15" markerHeight="15" orient="auto">
      <path d="M1,1 L15,8 L1,15 Z" fill="#ffffff" stroke="{INK}" stroke-width="1.4"/>
    </marker>
  </defs>
"""


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size=13, anchor="middle", fill=INK, weight="normal", style=""):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" '
        f'font-weight="{weight}" font-style="{style}" font-family="{FONT}">{esc(s)}</text>'
    )


def multiline(cx, cy, lines, size=13, gap=18, fill=INK, weight="normal"):
    first = cy - (len(lines) - 1) * gap / 2 + size * 0.35
    parts = [f'<text x="{cx}" y="{first:.1f}" font-size="{size}" text-anchor="middle" fill="{fill}" '
             f'font-weight="{weight}" font-family="{FONT}">']
    for i, ln in enumerate(lines):
        dy = 0 if i == 0 else gap
        parts.append(f'<tspan x="{cx}" dy="{dy}">{esc(ln)}</tspan>')
    parts.append("</text>")
    return "".join(parts)


def ellipse(cx, cy, rx, ry, lines, size=13, fill=TEAL_WASH, stroke=TEAL, gap=17):
    body = f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>'
    return body + multiline(cx, cy, lines, size=size, gap=gap)


def actor(x, y, label, scale=1.0):
    """简笔人物 + 下方角色名。x,y 为头部中心。"""
    s = scale
    g = [f'<g stroke="{INK}" stroke-width="1.8" fill="none">']
    g.append(f'<circle cx="{x}" cy="{y}" r="{11 * s}" fill="#ffffff"/>')
    g.append(f'<line x1="{x}" y1="{y + 11 * s}" x2="{x}" y2="{y + 39 * s}"/>')
    g.append(f'<line x1="{x - 15 * s}" y1="{y + 22 * s}" x2="{x + 15 * s}" y2="{y + 22 * s}"/>')
    g.append(f'<line x1="{x}" y1="{y + 39 * s}" x2="{x - 13 * s}" y2="{y + 60 * s}"/>')
    g.append(f'<line x1="{x}" y1="{y + 39 * s}" x2="{x + 13 * s}" y2="{y + 60 * s}"/>')
    g.append("</g>")
    g.append(text(x, y + 60 * s + 20, label, size=13.5, weight="600"))
    return "".join(g)


def line(x1, y1, x2, y2, dashed=False, marker_end=None, marker_start=None, stroke=TEAL_DARK, width=1.5, marker_color=None):
    extra = []
    if dashed:
        extra.append('stroke-dasharray="6 5"')
    if marker_end:
        extra.append(f'marker-end="url(#{marker_end})"')
    if marker_start:
        extra.append(f'marker-start="url(#{marker_start})"')
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{width}" '
        f'{" ".join(extra)}/>'
    )


def polyline(points, dashed=False, marker_end=None, stroke=TEAL_DARK, width=1.5):
    pts = " ".join(f"{x},{y}" for x, y in points)
    extra = 'stroke-dasharray="6 5"' if dashed else ""
    mk = f'marker-end="url(#{marker_end})"' if marker_end else ""
    return f'<polyline points="{pts}" fill="none" stroke="{stroke}" stroke-width="{width}" {extra} {mk}/>'


def svg(width, height, body, title):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        f"{DEFS}"
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>'
        f'<text x="24" y="34" font-size="18" font-weight="700" fill="{INK}" font-family="{FONT}">{esc(title)}</text>'
        f"{body}</svg>"
    )


# ----------------------------------------------------------------------------
# 1. 用例图
# ----------------------------------------------------------------------------
def build_usecase():
    W, H = 1280, 990
    parts = []

    # 系统边界
    parts.append(f'<rect x="230" y="70" width="790" height="880" rx="14" fill="#fbfbf7" stroke="{LINE}" stroke-width="1.4" stroke-dasharray="8 6"/>')
    parts.append(text(250, 96, "校园失物招领平台（系统边界）", size=15, weight="700", fill=TEAL_DARK, anchor="start"))

    # 参与者
    parts.append(actor(90, 175, "访客（未登录）"))
    parts.append(actor(90, 620, "普通用户"))
    parts.append(actor(1175, 540, "管理员"))
    # 普通用户 继承 访客（泛化三角指向父类）
    parts.append(line(90, 598, 90, 280, stroke=INK, width=1.5, marker_end="genArrow"))

    # 用例坐标
    ax, bx, cx = 360, 680, 950
    def uc(x, y, lines, rx=105, size=13):
        return ellipse(x, y, rx, 40, lines, size=size)

    # 第一列：访客 / 普通用户
    parts.append(uc(ax, 150, ["检索与筛选启事"]))
    parts.append(uc(ax, 245, ["查看启事详情"]))
    parts.append(uc(ax, 340, ["注册 / 登录"]))
    parts.append(uc(ax, 450, ["发布启事"]))
    parts.append(uc(ax, 545, ["提交认领申请"]))
    parts.append(uc(ax, 640, ["补充线索留言"]))
    parts.append(uc(ax, 735, ["审批认领申请"]))
    parts.append(uc(ax, 860, ["确认归还完成"]))
    # 第二列：被包含用例
    parts.append(ellipse(bx, 450, 112, 40, ["校验发布内容", "（分类 / 条数上限）"], size=12.5))
    parts.append(uc(bx, 640, ["校验启事状态"], rx=112))
    # 第三列：管理员
    parts.append(uc(cx, 450, ["管理分类"], rx=108))
    parts.append(uc(cx, 545, ["查看统计概览"], rx=108))
    parts.append(ellipse(cx, 640, 108, 40, ["管理全部启事", "（下架 / 删除）"], size=12.5))

    # 关联线：访客
    for y in (150, 245, 340):
        parts.append(line(114, 196, ax - 105, y, stroke=TEAL_DARK, width=1.4))
    # 关联线：普通用户
    parts.append(line(112, 628, ax - 105, 450, stroke=TEAL_DARK, width=1.4))
    parts.append(line(112, 634, ax - 105, 545, stroke=TEAL_DARK, width=1.4))
    parts.append(line(112, 640, ax - 105, 640, stroke=TEAL_DARK, width=1.4))
    parts.append(line(112, 646, ax - 105, 735, stroke=TEAL_DARK, width=1.4))
    parts.append(line(112, 660, ax - 105, 860, stroke=TEAL_DARK, width=1.4))
    # 关联线：管理员
    parts.append(line(1146, 536, cx + 108, 450, stroke=TEAL_DARK, width=1.4))
    parts.append(line(1148, 544, cx + 108, 545, stroke=TEAL_DARK, width=1.4))
    parts.append(line(1148, 556, cx + 108, 640, stroke=TEAL_DARK, width=1.4))

    # include：基用例 → 被包含用例
    parts.append(line(ax + 105, 450, bx - 112, 450, dashed=True, marker_end="openArrow"))
    parts.append(text((ax + 105 + bx - 112) / 2, 438, "«include»", size=11.5, fill=TEAL_DARK))
    parts.append(line(ax + 104, 560, bx - 108, 626, dashed=True, marker_end="openArrow"))
    parts.append(text(544, 566, "«include»", size=11.5, fill=TEAL_DARK))
    parts.append(line(ax + 104, 720, bx - 108, 654, dashed=True, marker_end="openArrow"))
    parts.append(text(544, 718, "«include»", size=11.5, fill=TEAL_DARK))

    # extend：扩展用例 → 被扩展用例
    parts.append(line(ax, 820, ax, 777, dashed=True, marker_end="openArrow"))
    parts.append(text(ax + 62, 806, "«extend»", size=11.5, fill=AMBER))

    # 说明框（右上空白区）
    parts.append(f'<rect x="586" y="128" width="420" height="140" rx="8" fill="{AMBER_WASH}" stroke="{AMBER}" stroke-width="1.2" stroke-dasharray="5 4"/>')
    parts.append(text(600, 152, "参与者说明", size=12.5, anchor="start", weight="700", fill=AMBER))
    notes = [
        "· 访客：浏览与检索启事、查看详情、注册与登录；",
        "· 普通用户：在访客能力基础上发布启事、提交认领申请、",
        "　 留言线索，并对本人启事的申请执行审批与确认归还；",
        "· 管理员：维护分类、查看统计，并可管理任意启事与认领申请。",
    ]
    for i, line_text in enumerate(notes):
        parts.append(text(600, 176 + i * 22, line_text, size=11.5, anchor="start", fill=INK))

    # 图例
    parts.append(f'<rect x="24" y="792" width="186" height="86" rx="10" fill="#fbfbf7" stroke="{LINE}" stroke-width="1.2"/>')
    parts.append(text(38, 816, "图例", size=12.5, anchor="start", weight="700"))
    parts.append(line(38, 836, 88, 836, dashed=True, marker_end="openArrow", width=1.3))
    parts.append(text(96, 840, "«include» 包含", size=11.5, anchor="start"))
    parts.append(line(38, 860, 88, 860, dashed=True, marker_end="openArrow", width=1.3))
    parts.append(text(96, 864, "«extend» 扩展", size=11.5, anchor="start"))

    return svg(W, H, "".join(parts), "图 3-1　校园失物招领平台用例图（作者：李其蔓 2024214355）")


# ----------------------------------------------------------------------------
# 2. 类图
# ----------------------------------------------------------------------------
def cls_box(x, y, w, title, attrs, methods=None, abstract=False):
    lh = 19
    head_h = 34
    attr_h = len(attrs) * lh + 12
    meth_h = (len(methods) * lh + 12) if methods else 0
    h = head_h + attr_h + meth_h
    parts = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#ffffff" stroke="{INK}" stroke-width="1.6"/>']
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{head_h}" rx="8" fill="{TEAL_WASH}" stroke="{INK}" stroke-width="1.6"/>')
    title_text = ("«abstract» " if abstract else "") + title
    parts.append(text(x + w / 2, y + 22, title_text, size=14, weight="700", fill=TEAL_DARK))
    parts.append(f'<line x1="{x}" y1="{y + head_h}" x2="{x + w}" y2="{y + head_h}" stroke="{INK}" stroke-width="1.2"/>')
    yy = y + head_h + 18
    for a in attrs:
        parts.append(text(x + 10, yy, a, size=12, anchor="start"))
        yy += lh
    if methods:
        my = y + head_h + attr_h
        parts.append(f'<line x1="{x}" y1="{my}" x2="{x + w}" y2="{my}" stroke="{INK}" stroke-width="1.2"/>')
        yy = my + 18
        for m in methods:
            parts.append(text(x + 10, yy, m, size=12, anchor="start"))
            yy += lh
    return "".join(parts), h


def build_class():
    W, H = 1270, 910
    parts = []

    user_xml, _ = cls_box(
        90, 60, 380,
        "User（用户）",
        ["- id: int", "- username: str", "- password_hash: str", "- nickname: str", "- phone: str",
         "- role: str", "- created_at: datetime"],
        ["+ is_admin(): bool"],
        abstract=True,
    )
    parts.append(user_xml)
    member_xml, _ = cls_box(70, 372, 200, "Member（普通用户）", ["（无新增成员）"])
    parts.append(member_xml)
    admin_xml, _ = cls_box(320, 372, 170, "Admin（管理员）", ["（无新增成员）"])
    parts.append(admin_xml)

    cat_xml, _ = cls_box(860, 60, 250, "Category（分类）", ["- id: int", "- name: str", "- sort_order: int"])
    parts.append(cat_xml)

    item_attrs = ["- id: int", "- type: lost / found", "- title: str", "- description: str", "- location: str",
                  "- happened_at: date", "- status: str", "- category_id: int", "- owner_id: int",
                  "- created_at: datetime", "- updated_at: datetime"]
    item_xml, _ = cls_box(760, 290, 400, "Item（失物 / 招领启事）", item_attrs,
                          ["+ close() / + reopen()", "+ can_manage(actor): bool"])
    parts.append(item_xml)

    claim_xml, _ = cls_box(60, 600, 360, "Claim（认领申请）",
                           ["- id: int", "- item_id: int", "- applicant_id: int", "- note: str", "- status: str",
                            "- created_at: datetime", "- decided_at: datetime"],
                           ["+ approve() / + reject()", "+ complete()"])
    parts.append(claim_xml)

    clue_xml, _ = cls_box(780, 690, 360, "Clue（线索留言）",
                          ["- id: int", "- item_id: int", "- author_id: int", "- content: str", "- created_at: datetime"])
    parts.append(clue_xml)

    # 泛化：Member / Admin -> User
    parts.append(line(170, 372, 250, 310, stroke=INK, width=1.5, marker_end="genArrow"))
    parts.append(line(405, 372, 350, 310, stroke=INK, width=1.5, marker_end="genArrow"))
    parts.append(text(470, 300, "继承（单表继承，role 列区分）", size=11.5, fill=LINE))

    # 关联与多重性
    # User 1 — 0..* Item（发布 / 拥有）
    parts.append(line(470, 150, 760, 380, stroke=INK, width=1.5))
    parts.append(text(492, 142, "1", size=13, weight="700"))
    parts.append(text(730, 372, "0..*", size=13, weight="700"))
    parts.append(text(640, 246, "发布 / 拥有", size=12, fill=TEAL_DARK))

    # Category 1 — 0..* Item
    parts.append(line(985, 163, 985, 290, stroke=INK, width=1.5))
    parts.append(text(999, 190, "1", size=13, weight="700"))
    parts.append(text(1004, 274, "0..*", size=13, weight="700"))
    parts.append(text(940, 238, "分类", size=12, fill=TEAL_DARK))

    # Item 1 — 0..* Claim（收到申请）
    parts.append(line(760, 520, 420, 640, stroke=INK, width=1.5))
    parts.append(text(750, 546, "1", size=13, weight="700"))
    parts.append(text(430, 668, "0..*", size=13, weight="700"))
    parts.append(text(600, 606, "收到认领申请", size=12, fill=TEAL_DARK))

    # User 1 — 0..* Claim（提交申请）
    parts.append(polyline([(90, 210), (24, 210), (24, 700), (60, 700)], stroke=INK, width=1.5))
    parts.append(text(58, 200, "1", size=13, weight="700"))
    parts.append(text(42, 692, "0..*", size=13, weight="700"))
    parts.append(text(30, 470, "提交申请", size=12, fill=TEAL_DARK, anchor="start"))
    parts[-1] = parts[-1].replace('text-anchor="middle"', 'text-anchor="start"')
    # 把竖排文字改成旋转标注
    parts[-1] = parts[-1].replace('<text ', f'<text transform="rotate(-90 36 470)" ')

    # Item 1 — 0..* Clue
    parts.append(line(950, 595, 950, 690, stroke=INK, width=1.5))
    parts.append(text(962, 616, "1", size=13, weight="700"))
    parts.append(text(962, 676, "0..*", size=13, weight="700"))
    parts.append(text(976, 646, "线索留言", size=12, fill=TEAL_DARK, anchor="start"))

    # User 1 — 0..* Clue（留言） —— 从页面右侧走廊绕行
    parts.append(polyline([(470, 205), (1218, 205), (1218, 762), (1140, 762)], stroke=INK, width=1.5))
    parts.append(text(486, 194, "1", size=13, weight="700"))
    parts.append(text(1168, 752, "0..*", size=13, weight="700"))
    parts.append(f'<text x="1228" y="470" font-size="12" fill="{TEAL_DARK}" text-anchor="middle" '
                 f'font-family="{FONT}" transform="rotate(90 1228 470)">提交线索</text>')

    # 注释
    parts.append(f'<rect x="470" y="748" width="266" height="128" rx="6" fill="{AMBER_WASH}" stroke="{AMBER}" stroke-width="1.2" stroke-dasharray="5 4"/>')
    parts.append(text(482, 770, "说明", size=12.5, anchor="start", weight="700", fill=AMBER))
    for i, s in enumerate(["1. User 为抽象父类，Member / Admin 为子类；",
                           "2. User 与 Item 通过 Claim 形成多对多关联；",
                           "3. User 与 Item 通过 Clue 形成多对多关联；",
                           "4. Claim / Clue 随 Item 删除而级联删除。"]):
        parts.append(text(482, 790 + i * 19, s, size=11.5, anchor="start", fill=INK))

    return svg(W, H, "".join(parts), "图 3-2　校园失物招领平台类图（作者：李其蔓 2024214355）")


# ----------------------------------------------------------------------------
# 3. 状态图
# ----------------------------------------------------------------------------
def build_state():
    W, H = 1120, 660
    parts = []

    def state_box(x, y, w, h, title, sub=None, fill=TEAL_WASH, stroke=TEAL):
        r = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="26" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>']
        if sub:
            r.append(text(x + w / 2, y + h / 2 - 4, title, size=14.5, weight="700"))
            r.append(text(x + w / 2, y + h / 2 + 16, sub, size=11.5, fill=LINE))
        else:
            r.append(text(x + w / 2, y + h / 2 + 5, title, size=14.5, weight="700"))
        return "".join(r)

    # 初始状态
    parts.append(f'<circle cx="70" cy="140" r="11" fill="{INK}"/>')
    parts.append(text(70, 172, "初始", size=11.5, fill=LINE))

    # 四个状态
    parts.append(state_box(180, 100, 190, 80, "展示中", "published"))
    parts.append(state_box(490, 100, 190, 80, "认领中", "claiming"))
    parts.append(state_box(800, 100, 190, 80, "已完成", "completed"))

    parts.append(state_box(180, 350, 190, 80, "已下架", "closed", fill="#f1f0ea", stroke=LINE))

    # 终态（已完成 → 终态；已删除为另一个终态）
    parts.append(f'<circle cx="1062" cy="140" r="13" fill="#ffffff" stroke="{INK}" stroke-width="1.8"/>')
    parts.append(f'<circle cx="1062" cy="140" r="6.5" fill="{INK}"/>')
    parts.append(text(1062, 174, "终态", size=11.5, fill=LINE))

    parts.append(f'<circle cx="560" cy="430" r="13" fill="#ffffff" stroke="{INK}" stroke-width="1.8"/>')
    parts.append(f'<circle cx="560" cy="430" r="6.5" fill="{INK}"/>')
    parts.append(text(560, 464, "已删除（终态）", size=12, fill=INK))

    # 迁移：初始 → 展示中
    parts.append(line(81, 140, 178, 140, marker_end="fillArrow", stroke=INK, width=1.6))
    parts.append(text(130, 128, "发布", size=11.5, fill=INK))

    # 展示中 → 认领中
    parts.append(line(370, 140, 488, 140, marker_end="fillArrow", stroke=INK, width=1.6))
    parts.append(text(430, 116, "通过认领申请", size=12, fill=INK))
    parts.append(text(430, 160, "[有待处理申请]", size=10.5, fill=LINE))

    # 认领中 → 已完成
    parts.append(line(680, 140, 798, 140, marker_end="fillArrow", stroke=INK, width=1.6))
    parts.append(text(740, 116, "确认归还完成", size=12, fill=INK))
    parts.append(text(740, 160, "[线下交接完成]", size=10.5, fill=LINE))

    # 已完成 → 终态
    parts.append(line(990, 140, 1047, 140, marker_end="fillArrow", stroke=INK, width=1.6))
    parts.append(text(1018, 126, "结束", size=11, fill=INK))

    # 展示中 → 已下架（下架） / 已下架 → 展示中（重新上架）
    parts.append(line(250, 180, 250, 348, marker_end="fillArrow", stroke=INK, width=1.6))
    parts.append(text(238, 268, "下架", size=12, fill=INK, anchor="end"))
    parts.append(line(302, 350, 302, 182, marker_end="fillArrow", stroke=INK, width=1.6))
    parts.append(text(314, 268, "重新上架", size=12, fill=INK, anchor="start"))

    # 已下架 → 已删除
    parts.append(line(370, 390, 546, 425, marker_end="fillArrow", stroke=INK, width=1.6))
    parts.append(text(452, 384, "删除", size=12, fill=INK))
    parts.append(text(452, 436, "[无已通过认领记录]", size=10.5, fill=LINE))

    # 说明
    parts.append(f'<rect x="620" y="300" width="470" height="120" rx="8" fill="{AMBER_WASH}" stroke="{AMBER}" stroke-width="1.2" stroke-dasharray="5 4"/>')
    parts.append(text(636, 324, "迁移约束（对应 item_service.py / claim_service.py）", size=12, anchor="start", weight="700", fill=AMBER))
    notes = [
        "· 仅「展示中」可修改、可提交认领申请、可下架；",
        "· 通过一条申请时，同启事其他待处理申请自动置为已驳回；",
        "· 「展示中」或「已下架」且无已通过 / 已完成认领记录时可删除；",
        "· 「已完成」为最终业务状态，不允许再修改或删除。",
    ]
    for i, s in enumerate(notes):
        parts.append(text(636, 346 + i * 19, s, size=11.5, anchor="start", fill=INK))

    return svg(W, H, "".join(parts), "图 3-3　启事（Item）对象状态图（作者：李其蔓 2024214355）")


if __name__ == "__main__":
    (OUT / "uml-usecase.svg").write_text(build_usecase(), encoding="utf-8")
    (OUT / "uml-class.svg").write_text(build_class(), encoding="utf-8")
    (OUT / "uml-state.svg").write_text(build_state(), encoding="utf-8")
    print("已生成：uml-usecase.svg / uml-class.svg / uml-state.svg")
