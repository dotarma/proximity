<p align="right">
  <b>English</b> | <a href="README.vi.md">Tiếng Việt</a>
</p>

# Proximity — Super-HD Multi-Size Cross & Dynamic Dot Cursors

A one-of-a-kind cursor collection rooted in the **Cross Series** lineage: four sculpted tapered needle-arms hovering in magnetic proximity around a floating center core (`.`) — plus special **Dynamic Morphing Dot (`.` & `▪`)** editions with zero crosshairs.

Every pack embeds native **Super-HD multi-size resolutions (`32×32`, `48×48`, `64×64` + HiDPI `96 / 128 / 256 px`)** and **60 FPS `.ani` animations** (`JifRate = 1`).

---

## 1. Proximity Dot — Dynamic Morphing (`.`)
`Proximity-Dot-White` · `Proximity-Dot-Black`

No crosshairs — a pure singular **`.` dot** that morphs fluidly at 60 FPS using analytical **metaball smooth-minimum SDFs**: liquid droplet orbit (`working.ani`), spinning twin-droplet morph (`busy.ani`), and magnetic halo ring (`link.ani`).

![Proximity Dot Dynamic Morphing 1920x1080](previews/proximity_dot_1920x1080.gif)

---

## 2. Proximity Dot Square — Dynamic Square Morphing (`▪`)
`Proximity-Dot-Square-White` · `Proximity-Dot-Square-Black`

100% orthogonal **square dot (`▪`)** counterpart with zero circles or rounded caps — crisp 90° square-perimeter satellite orbit (`working.ani`), kinetic square stretch/split/coalesce morph (`busy.ani`), breathing square halo (`link.ani`), and architectural square badges across all 17 roles.

![Proximity Dot Square Dynamic Morphing 1920x1080](previews/proximity_dot_square_1920x1080.gif)

---

## 3. Proximity Cross — Frosted Acrylic
`Proximity-Acrylic-Frost` · `Proximity-Acrylic-Smoke`

Translucent **Windows 11 Frosted Acrylic glass** arms with deterministic frosted micro-grain, diagonal specular catchlight, directional glass bevels, and a crisp luminous center `.` pinpoint.

![Proximity Frosted Acrylic 1920x1080](previews/proximity_acrylic_1920x1080.gif)

---

## 4. Proximity Cross — Solid Monochrome
`Proximity-Solid-White` · `Proximity-Solid-Black`

Tapered Proximity cross geometry in crisp **Solid White** and **Solid Black** with opposite-polarity hairline rims and soft elevation shadows.

![Proximity Solid Monochrome 1920x1080](previews/proximity_solid_1920x1080.gif)

---

## 5. Proximity Cross — Invert HD
`Proximity-Invert`

True **1bpp Hardware XOR Screen Inversion (`~ScreenColor`)** rendered analytically up to `256 × 256` px with radial breathing `busy.ani` and a tapered 60 FPS orbiting comet.

![Proximity Invert HD 1920x1080](previews/proximity_invert_1920x1080.gif)

---

## Installation & Multi-Size Selection (`32 / 48 / 64 px`)

### PowerShell (No Admin Required)

Run `Apply-Cursor.ps1` inside any edition folder and choose `-Size 32`, `-Size 48`, or `-Size 64`:

```powershell
# Default 32x32 px:
powershell -ExecutionPolicy Bypass -File .\Proximity-Acrylic-Frost\Apply-Cursor.ps1

# 48x48 px:
powershell -ExecutionPolicy Bypass -File .\Proximity-Dot-White\Apply-Cursor.ps1 -Size 48

# 64x64 px:
powershell -ExecutionPolicy Bypass -File .\Proximity-Invert\Apply-Cursor.ps1 -Size 64

# Restore Windows Default anytime:
powershell -ExecutionPolicy Bypass -File .\Proximity-Solid-White\Apply-Cursor.ps1 -RestoreDefault
```

You can also right-click `Install.inf` → **Install**, or manage exact pixel sizing (`16–256 px`) visually using **[WCH — Windows Cursor Helper](https://github.com/dotarma/WCH)**.

---

## Build from Source

Requires Python 3.10+, `numpy`, and `Pillow`:

```powershell
pip install numpy pillow
python generate_proximity.py
```

---

## Cross Series Ecosystem

[WCH](https://github.com/dotarma/WCH) · [cross-special](https://github.com/dotarma/cross-special) · [crossplus](https://github.com/dotarma/crossplus) · [hyphencross](https://github.com/dotarma/hyphencross) · [CHRD](https://github.com/dotarma/CHRD)

Licensed under **MIT** — [LICENSE.md](LICENSE.md) | [LICENSE.vi.md](LICENSE.vi.md).
