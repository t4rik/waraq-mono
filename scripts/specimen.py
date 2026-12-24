"""Print sample lines to check a font in a terminal. It only prints.

Every line has 7 words with the same letter counts (2 3 3 4 5 2 4),
so all lines are 29 cells wide in a monospace font.
"""

SAMPLES = [
    ("English", "He ate the cold bread of home"),
    ("Numbers", "12 123 123 1234 12345 12 1234"),
    ("Arabic", "صف خلق خود كمثل الشمس إذ بزغت"),
    ("Arabic numbers", "١٢ ١٢٣ ١٢٣ ١٢٣٤ ١٢٣٤٥ ١٢ ١٢٣٤"),
    ("Latin with accents", "Où été qui très fêtée là Köln"),
    ("Arabic with tashkeel", "صِفْ خَلْقَ خَوْدٍ كَمِثْلِ الشَّمْسِ إِذْ بَزَغَتْ"),
]

for label, text in SAMPLES:
    print(label)
    print(text)
    print()
