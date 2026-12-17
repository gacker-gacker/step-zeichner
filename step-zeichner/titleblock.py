"""Zeichnungskopf, Koordinaten in Pixeln der Vorlage (1080 x 290, y nach unten)."""
import os
LOGO = os.path.join(os.path.dirname(__file__), "logo.png")
F = 180/1077  # mm je Pixel, Kopf = 180 mm breit

H = [(y, 2, 1079) for y in (4, 32, 61, 89, 118, 231, 289)] + [(174, 236, 1079)]
V = [(2, 4, 289), (1079, 4, 289), (75, 4, 89), (870, 4, 89), (959, 4, 89), (236, 118, 231),
     (318, 174, 231), (779, 118, 231), (870, 118, 289), (959, 118, 174)]
LABELS = [(5, 76, "Index"), (78, 76, "Art der Änderung"), (873, 76, "Zeichner"), (962, 76, "Datum"),
          (240, 133, "Bauvorhaben"), (781, 133, "Auftrag-Nr."), (873, 133, "Zeichner"), (962, 133, "Datum"),
          (240, 190, "Los"), (321, 190, "Zuordnung"), (781, 190, "Maßstab"), (873, 190, "Oberfläche"),
          (873, 246, "Zeichnungs-Nr"),
          (11, 253, "Diese Unterlage ist urheberrechtlich geschützt. Ihre Vervielfältigung, Mitteilung oder Überlassung an Dritte, sowie die"),
          (11, 275, "Verwertung ohne unser Einverständnis ist untersagt und gemäß §106ff. UrhG und §18 UWG strafbar!")]
FIELDS = {"bauvorhaben": (240, 163), "auftrag": (781, 163), "zeichner": (873, 163), "datum": (962, 163),
          "los": (240, 219), "zuordnung": (321, 219), "massstab": (781, 219),
          "oberflaeche": (873, 219), "nummer": (873, 275)}

def elements(data, x0, y0, k=1.0):
    """Liefert Linien und Texte in mm; (x0, y0) = linke untere Ecke."""
    f = F*k
    pt = lambda x, y: (x0+(x-2)*f, y0+(289-y)*f)
    lines = [(pt(a, y), pt(b, y)) for y, a, b in H] + [(pt(x, a), pt(x, b)) for x, a, b in V]
    texts = [(pt(x, y), s, 14*f) for x, y, s in LABELS]
    texts += [(pt(*p), str(data.get(key, "")), 17*f) for key, p in FIELDS.items()]
    return lines, texts, (*pt(4, 230), 231*f, 110*f)
