#!/usr/bin/env python3
"""
generate_vscode_context.py

Generates a single mock screenshot of a full VS Code window showing where
the AI Usage Counter extension features appear:
  • Status Bar item (bottom-right gold pill)
  • Sidebar Tree View (activity bar panel, left)
  • The editor remains visible for spatial context

Output: docs/screenshots/vscode-context-preview.png
Does NOT modify any other screenshots.
"""

import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# ── Fonts ──────────────────────────────────────────────────────────────────────
MONO  = "/usr/share/fonts/TTF/HackNerdFontMono-Regular.ttf"
SANS  = "/usr/share/fonts/TTF/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"

# ── VS Code Dark+ colour palette ───────────────────────────────────────────────
C_TITLE    = (60,  60,  60)
C_ACT_BAR  = (51,  51,  51)
C_SIDEBAR  = (37,  37,  38)
C_EDITOR   = (30,  30,  30)
C_TAB_BAR  = (45,  45,  45)
C_STATUS   = (0,   122, 204)
C_BLUE     = (0,   122, 204)
C_TEXT     = (204, 204, 204)
C_DIM      = (133, 133, 133)
C_SEP      = (64,  64,  64)
C_GOLD     = (200, 168, 44)
C_GOLD_TXT = (26,  26,  26)
C_HILIGHT  = (0,   70,  120)

# ── Syntax colours ─────────────────────────────────────────────────────────────
C_KW   = (86,  156, 214)
C_STR  = (206, 145, 120)
C_TYPE = (78,  201, 176)
C_CMT  = (106, 153, 85)
C_FN   = (220, 220, 170)
C_VAR  = (156, 220, 254)
C_PUN  = (212, 212, 212)


def rtext(draw, x, y, text, font, color):
    """Right-align text ending at x."""
    w = draw.textlength(text, font=font)
    draw.text((x - w, y), text, fill=color, font=font)


def main():
    W, H = 1280, 780
    S = 2                               # super-sample scale
    cW, cH = W * S, H * S

    img  = Image.new("RGB", (cW, cH), C_EDITOR)
    draw = ImageDraw.Draw(img)

    # ── Load fonts ─────────────────────────────────────────────────────────────
    f_mono_sm = ImageFont.truetype(MONO,   11 * S)
    f_mono_md = ImageFont.truetype(MONO,   13 * S)
    f_sans_sm = ImageFont.truetype(SANS,   11 * S)
    f_sans_md = ImageFont.truetype(SANS,   12 * S)
    f_sans_bd = ImageFont.truetype(SANS_B, 11 * S)
    f_sans_lg = ImageFont.truetype(SANS,   13 * S)
    f_sans_hd = ImageFont.truetype(SANS_B, 10 * S)

    # ── Layout dims (logical px) ───────────────────────────────────────────────
    TH  = 30    # title bar
    MH  = 25    # menu bar
    AW  = 48    # activity bar width
    SW  = 270   # sidebar width
    SBH = 23    # status bar height

    cy0 = (TH + MH) * S          # top of content area
    ch  = (H - TH - MH - SBH) * S

    # ══════════════════════════════════════════════════════════════════════════
    # TITLE BAR
    # ══════════════════════════════════════════════════════════════════════════
    draw.rectangle([0, 0, cW, TH * S], fill=C_TITLE)
    title = "GenerativeAI-usage-Counter — Visual Studio Code"
    tw = draw.textlength(title, font=f_sans_lg)
    draw.text(((cW - tw) // 2, 8 * S), title, fill=C_TEXT, font=f_sans_lg)
    # Minimise / Maximise / Close dashes (Windows-style)
    for i, sym in enumerate(["—", "□", "✕"]):
        draw.text(((W - 120 + i * 38) * S, 9 * S), sym, fill=C_DIM, font=f_sans_sm)

    # ══════════════════════════════════════════════════════════════════════════
    # MENU BAR
    # ══════════════════════════════════════════════════════════════════════════
    draw.rectangle([0, TH * S, cW, (TH + MH) * S], fill=C_TITLE)
    mx = 10 * S
    for item in ["File", "Edit", "Selection", "View", "Go", "Run", "Terminal", "Help"]:
        draw.text((mx, (TH + 6) * S), item, fill=C_DIM, font=f_sans_sm)
        mx += int(draw.textlength(item, font=f_sans_sm)) + 16 * S

    # ══════════════════════════════════════════════════════════════════════════
    # ACTIVITY BAR
    # ══════════════════════════════════════════════════════════════════════════
    draw.rectangle([0, cy0, AW * S, cy0 + ch], fill=C_ACT_BAR)

    def act_icon(iy, active, kind):
        cx = 24 * S
        cy = iy * S
        col = (255, 255, 255) if active else C_DIM
        if active:
            draw.rectangle([0, (iy - 18) * S, 3 * S, (iy + 18) * S], fill=C_BLUE)
        if kind == "files":
            draw.rectangle([cx-10*S, cy-9*S, cx+3*S,  cy+9*S],  outline=col, width=S)
            draw.rectangle([cx-6*S,  cy-13*S, cx+7*S, cy+5*S],  outline=col, width=S)
        elif kind == "search":
            draw.ellipse([cx-9*S, cy-11*S, cx+3*S, cy+1*S], outline=col, width=S)
            draw.line([cx+1*S, cy-1*S, cx+8*S, cy+7*S], fill=col, width=S)
        elif kind == "git":
            draw.ellipse([cx-10*S, cy-9*S,  cx-4*S, cy-3*S], outline=col, width=S)
            draw.ellipse([cx+4*S,  cy-9*S,  cx+10*S, cy-3*S], outline=col, width=S)
            draw.ellipse([cx-3*S,  cy+4*S,  cx+3*S, cy+10*S], outline=col, width=S)
            draw.line([cx-7*S, cy-3*S, cx-7*S, cy+7*S], fill=col, width=S)
            draw.line([cx-7*S, cy+7*S, cx, cy+7*S], fill=col, width=S)
        elif kind == "run":
            draw.polygon([(cx-8*S, cy-10*S), (cx+10*S, cy), (cx-8*S, cy+10*S)], fill=col)
        elif kind == "ext":
            draw.rectangle([cx-9*S, cy-9*S, cx+1*S,  cy+1*S],  outline=col, width=S)
            draw.rectangle([cx+1*S, cy+1*S, cx+11*S, cy+11*S], outline=col, width=S)
            draw.rectangle([cx-9*S, cy+1*S, cx+1*S,  cy+11*S], fill=col)
            draw.rectangle([cx+1*S, cy-9*S, cx+11*S, cy+1*S],  fill=col)
        elif kind == "ai":
            # Lightning bolt — highlighted
            draw.polygon([
                (cx+2*S,  cy-13*S),
                (cx-5*S,  cy+1*S),
                (cx+1*S,  cy+1*S),
                (cx-3*S,  cy+13*S),
                (cx+6*S,  cy-1*S),
                (cx+1*S,  cy-1*S),
            ], fill=col)

    BASE = TH + MH
    for iy, kind, active in [
        (BASE + 40,  "files",  False),
        (BASE + 104, "search", False),
        (BASE + 168, "git",    False),
        (BASE + 232, "run",    False),
        (BASE + 296, "ext",    False),
        (BASE + 390, "ai",     True),   # ← AI Usage active
    ]:
        act_icon(iy, active, kind)

    draw.rectangle([AW * S, cy0, AW * S + S, cy0 + ch], fill=C_SEP)

    # ══════════════════════════════════════════════════════════════════════════
    # SIDEBAR — AI USAGE TREE VIEW
    # ══════════════════════════════════════════════════════════════════════════
    sx = AW * S
    sw = SW * S
    draw.rectangle([sx, cy0, sx + sw, cy0 + ch], fill=C_SIDEBAR)

    # Section header
    draw.text((sx + 12 * S, cy0 + 10 * S), "AI USAGE", fill=(187, 188, 190), font=f_sans_hd)

    # Action icon strip (refresh)
    rx = sx + sw - 28 * S
    ry = cy0 + 9 * S
    draw.arc([rx, ry, rx + 12 * S, ry + 12 * S], start=20, end=340, fill=C_DIM, width=S)
    draw.polygon([(rx + 11 * S, ry + 3 * S),
                  (rx + 14 * S, ry - 1 * S),
                  (rx + 14 * S, ry + 7 * S)], fill=C_DIM)

    draw.rectangle([sx, cy0 + 28 * S, sx + sw, cy0 + 29 * S], fill=C_SEP)

    # Provider tree items
    providers = [
        ("Claude Code",    "$116.86", "225.6k in · 2.0M out",    True),
        ("Gemini CLI",     "$4.57",   "33.3M in · 163.1k out",   False),
        ("ChatGPT",        "$0.00",   "0 in · 0 out",            False),
        ("Codex",          "$0.00",   "0 in · 0 out",            False),
        ("GitHub Copilot", "$0.00",   "0 in · 0 out",            False),
    ]

    ITEM_H = 38 * S
    ty = cy0 + 32 * S

    for name, cost, detail, active in providers:
        if active:
            draw.rectangle([sx, ty, sx + sw, ty + ITEM_H], fill=C_HILIGHT)

        # Row: indent + icon dot + name + cost (dim)
        dot_x = sx + 18 * S
        dot_y = ty + 12 * S
        dot_col = C_GOLD if active else (100, 100, 100)
        draw.ellipse([dot_x - 3*S, dot_y - 3*S, dot_x + 3*S, dot_y + 3*S], fill=dot_col)

        name_col = (255, 255, 255) if active else C_TEXT
        draw.text((sx + 28*S, ty + 5*S), name, fill=name_col, font=f_sans_md)

        cost_w = draw.textlength(cost, font=f_sans_sm)
        cost_col = C_GOLD if active else C_DIM
        draw.text((sx + sw - cost_w - 8*S, ty + 5*S), cost, fill=cost_col, font=f_sans_sm)

        draw.text((sx + 28*S, ty + 20*S), detail, fill=C_DIM, font=f_sans_sm)

        ty += ITEM_H
        draw.rectangle([sx, ty, sx + sw, ty + S], fill=C_SEP)

    draw.rectangle([sx + sw, cy0, sx + sw + S, cy0 + ch], fill=C_SEP)

    # ══════════════════════════════════════════════════════════════════════════
    # EDITOR — TAB BAR + CODE
    # ══════════════════════════════════════════════════════════════════════════
    ex = (AW + SW) * S
    ew = cW - ex
    TAB_H = 35 * S

    draw.rectangle([ex, cy0, cW, cy0 + TAB_H], fill=C_TAB_BAR)

    # Active tab
    act_label = "extension.ts"
    atw = int(draw.textlength(act_label, font=f_sans_md)) + 32 * S
    draw.rectangle([ex, cy0, ex + atw, cy0 + TAB_H], fill=C_EDITOR)
    draw.rectangle([ex, cy0, ex + atw, cy0 + 2 * S], fill=C_BLUE)
    draw.text((ex + 12*S, cy0 + 10*S), act_label, fill=(255,255,255), font=f_sans_md)
    # × close
    cx2 = ex + atw - 16*S
    cy2 = cy0 + 14*S
    draw.line([cx2, cy2, cx2+7*S, cy2+7*S], fill=C_DIM, width=S)
    draw.line([cx2+7*S, cy2, cx2, cy2+7*S], fill=C_DIM, width=S)

    # Inactive tabs
    tab_off = ex + atw
    for tab in ["treeView.ts", "parser.ts"]:
        tw2 = int(draw.textlength(tab, font=f_sans_md)) + 32 * S
        draw.text((tab_off + 12*S, cy0 + 10*S), tab, fill=C_DIM, font=f_sans_md)
        tab_off += tw2

    # Editor body
    eb_y = cy0 + TAB_H
    draw.rectangle([ex, eb_y, cW, cy0 + ch], fill=C_EDITOR)

    # Gutter
    GW = 48 * S
    code_x = ex + GW + 10 * S
    code_y = eb_y + 14 * S
    LH = 20 * S   # line height

    code = [
        [("import",  C_KW),  (" * ",  C_PUN), ("as",    C_KW), (" vscode ", C_PUN),
         ("from",   C_KW),  (" 'vscode'", C_STR), (";", C_PUN)],

        [("import",  C_KW),  (" { ", C_PUN), ("getStats", C_FN), (" } ", C_PUN),
         ("from",   C_KW),  (" './parser'", C_STR), (";", C_PUN)],

        [("", C_PUN)],

        [("export",  C_KW),  (" function ", C_KW), ("activate", C_FN),
         ("(context: ", C_PUN), ("vscode", C_VAR), (".", C_PUN),
         ("ExtensionContext", C_TYPE), (") {", C_PUN)],

        [("    ", C_PUN), ("const", C_KW), (" stats ", C_PUN),
         ("= ", C_PUN), ("getStats", C_FN), ("();", C_PUN)],

        [("", C_PUN)],

        [("    ", C_PUN), ("// Register status bar item", C_CMT)],

        [("    ", C_PUN), ("const", C_KW), (" statusBar ", C_PUN),
         ("= vscode", C_VAR), (".", C_PUN), ("window", C_VAR), (".", C_PUN),
         ("createStatusBarItem", C_FN), ("(", C_PUN)],

        [("        vscode", C_VAR), (".", C_PUN), ("StatusBarAlignment", C_TYPE),
         (".", C_PUN), ("Right", C_VAR), (", 100);", C_PUN)],

        [("    statusBar", C_VAR), (".", C_PUN), ("text", C_VAR),
         (" = ", C_PUN), ("`⚡ AI: $${totalCost.toFixed(2)}`", C_STR), (";", C_PUN)],

        [("    statusBar", C_VAR), (".", C_PUN), ("show", C_FN), ("();", C_PUN)],

        [("", C_PUN)],

        [("    ", C_PUN), ("// Register sidebar tree view (Activity Bar)", C_CMT)],

        [("    vscode", C_VAR), (".", C_PUN), ("window", C_VAR), (".", C_PUN),
         ("registerTreeDataProvider", C_FN), ("(", C_PUN)],

        [("        ", C_PUN), ("'aiUsageExplorer'", C_STR),
         (", new ", C_PUN), ("ProviderTreeDataProvider", C_TYPE), ("(stats)", C_PUN)],

        [("    );", C_PUN)],
        [("}", C_PUN)],
    ]

    ACTIVE_LINE = 10  # the statusBar.text line

    for i, segs in enumerate(code):
        ln = i + 1
        lx = ex + GW - int(draw.textlength(str(ln), font=f_mono_sm)) - 8 * S
        draw.text((lx, code_y + i * LH), str(ln), fill=C_DIM, font=f_mono_sm)

        if ln == ACTIVE_LINE:
            draw.rectangle([ex + GW, code_y + i * LH - 2*S,
                            cW,      code_y + i * LH + LH - 2*S], fill=(40, 40, 42))

        cur_x = code_x
        for txt, col in segs:
            draw.text((cur_x, code_y + i * LH), txt, fill=col, font=f_mono_sm)
            cur_x += int(draw.textlength(txt, font=f_mono_sm))

    # Blinking cursor on active line
    bl_x = code_x + sum(int(draw.textlength(t, font=f_mono_sm)) for t, _ in code[ACTIVE_LINE - 1][:6])
    draw.rectangle([bl_x, code_y + (ACTIVE_LINE-1)*LH,
                    bl_x + S, code_y + (ACTIVE_LINE-1)*LH + LH - 4*S], fill=(255,255,255))

    # ══════════════════════════════════════════════════════════════════════════
    # STATUS BAR
    # ══════════════════════════════════════════════════════════════════════════
    sbar_y = (H - SBH) * S
    draw.rectangle([0, sbar_y, cW, cH], fill=C_STATUS)

    # Left items
    draw.text((10*S, sbar_y + 5*S), "⎇  main", fill=(255,255,255), font=f_sans_sm)
    draw.text((80*S, sbar_y + 5*S), "✓ origin/main", fill=(255,255,255), font=f_sans_sm)

    # Right items (right-to-left)
    right_items = ["UTF-8", "TypeScript", "Ln 10, Col 18"]
    rx = cW - 10 * S
    for item in right_items:
        rtext(draw, rx, sbar_y + 5*S, item, f_sans_sm, (255,255,255))
        rx -= int(draw.textlength(item, font=f_sans_sm)) + 20 * S

    # ── Gold ⚡ AI pill ────────────────────────────────────────────────────────
    ai_label = "⚡ AI: $121.43"
    ai_w = int(draw.textlength(ai_label, font=f_sans_bd))
    pad = 8 * S
    pill_x = rx - ai_w - pad * 2
    pill_y = sbar_y + 2 * S
    pill_h = SBH * S - 4 * S
    draw.rounded_rectangle([pill_x, pill_y, pill_x + ai_w + pad * 2, pill_y + pill_h],
                            radius=3 * S, fill=C_GOLD)
    draw.text((pill_x + pad, sbar_y + 5 * S), ai_label, fill=C_GOLD_TXT, font=f_sans_bd)

    # ══════════════════════════════════════════════════════════════════════════
    # Annotation callout arrows
    # ══════════════════════════════════════════════════════════════════════════
    ANNO_COL = (255, 80, 80)

    def callout(ax, ay, label, font):
        """Small red label with a line."""
        draw.text((ax, ay), label, fill=ANNO_COL, font=font)

    # 1 — Activity bar arrow
    callout(54 * S, (TH + MH + 370) * S,
            "← Sidebar: AI Usage Panel", f_sans_bd)

    # 2 — Status bar pill arrow
    callout((pill_x // S - 190) * S, sbar_y - 18 * S,
            "Status Bar →", f_sans_bd)

    # ══════════════════════════════════════════════════════════════════════════
    # Downscale & save
    # ══════════════════════════════════════════════════════════════════════════
    out_dir  = Path(__file__).parent / "docs" / "screenshots"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "vscode-context-preview.png"

    img.resize((W, H), Image.Resampling.LANCZOS).save(out_path, "PNG")
    print(f"✔ Saved {out_path}")


if __name__ == "__main__":
    main()
