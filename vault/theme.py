# name: (dark bg, dark card, accent, mid, highlight)
PALETTES = {
    "violet": ("#170a2e", "#25134a", "#9333ea", "#c026d3", "#f472b6"),
    "aqua":   ("#06201f", "#0d3331", "#0d9488", "#0f766e", "#2dd4bf"),
    "rose":   ("#270a1a", "#40122c", "#db2777", "#be185d", "#f9a8d4"),
    "ocean":  ("#0b1430", "#132247", "#2563eb", "#0891b2", "#38bdf8"),
    "steel":  ("#0f1b22", "#1a2d37", "#4b7f94", "#3b6677", "#a5d8e6"),
}
C = {}

def use(name):
    name = name if name in PALETTES else "violet"
    C.update(zip(("bg", "card", "accent", "mid", "hi"), PALETTES[name]), name=name)

use("violet")
