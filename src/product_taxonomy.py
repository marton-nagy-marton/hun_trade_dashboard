"""HS2-based product groupings for dashboard selection and comparison."""

from src.reference import HS2_NAMES

_SECOND_LEVEL_GROUPS = {
    "Állati eredetű termékek": ("01", "02", "03", "04", "05"),
    "Növényi termékek": ("06", "07", "08", "09", "10", "11", "12", "13", "14"),
    "Zsírok és olajok": ("15",),
    "Feldolgozott élelmiszerek, italok és dohány": tuple(f"{code:02d}" for code in range(16, 25)),
    "Ásványi termékek": ("25", "26", "27"),
    "Vegyi termékek": tuple(f"{code:02d}" for code in range(28, 39)),
    "Műanyagáruk": ("39",),
    "Gumiáruk": ("40",),
    "Bőr-, szőrmeáruk és nyergek": ("41", "42", "43"),
    "Fa-, parafa- és szalmaáruk": ("44", "45", "46"),
    "Papíripari termékek és nyomtatványok": ("47", "48", "49"),
    "Textilanyagok": tuple(f"{code:02d}" for code in range(50, 61)),
    "Ruházat és konfekcionált textiláruk": ("61", "62", "63"),
    "Lábbeli, fejfedők és tolláruk": ("64", "65", "66", "67"),
    "Kő-, üveg- és kerámiatermékek": ("68", "69", "70"),
    "Nemesfémek és drágakövek": ("71",),
    "Vas- és acéltermékek": ("72", "73"),
    "Színesfémek": ("74", "75", "76", "78", "79", "80", "81"),
    "Fémáruk és szerszámok": ("82", "83"),
    "Gépek és mechanikus berendezések": ("84",),
    "Elektromos gépek és berendezések": ("85",),
    "Vasúti és közúti járművek": ("86", "87"),
    "Légi járművek és hajók": ("88", "89"),
    "Optikai, mérő- és orvosi műszerek": ("90",),
    "Órák és hangszerek": ("91", "92"),
    "Fegyverek és lőszerek": ("93",),
    "Bútorok, játékok és feldolgozott áruk": ("94", "95", "96"),
    "Művészeti, bizalmas és egyéb termékadatok": ("00", "97", "99"),
}

_SECOND_TO_TOP = {
    "Állati eredetű termékek": "Állati és növényi termékek",
    "Növényi termékek": "Állati és növényi termékek",
    "Zsírok és olajok": "Élelmiszerek, italok és dohány",
    "Feldolgozott élelmiszerek, italok és dohány": "Élelmiszerek, italok és dohány",
    "Ásványi termékek": "Ásványi termékek",
    "Vegyi termékek": "Vegyi, műanyag- és gumiáruk",
    "Műanyagáruk": "Vegyi, műanyag- és gumiáruk",
    "Gumiáruk": "Vegyi, műanyag- és gumiáruk",
    "Bőr-, szőrmeáruk és nyergek": "Bőr- és szőrmeáruk",
    "Fa-, parafa- és szalmaáruk": "Fa-, papír- és nyomdaipari termékek",
    "Papíripari termékek és nyomtatványok": "Fa-, papír- és nyomdaipari termékek",
    "Textilanyagok": "Textil- és ruházati termékek",
    "Ruházat és konfekcionált textiláruk": "Textil- és ruházati termékek",
    "Lábbeli, fejfedők és tolláruk": "Lábbeli és kapcsolódó áruk",
    "Kő-, üveg- és kerámiatermékek": "Kő-, üveg- és kerámiatermékek",
    "Nemesfémek és drágakövek": "Nemesfémek és drágakövek",
    "Vas- és acéltermékek": "Fémek és fémáruk",
    "Színesfémek": "Fémek és fémáruk",
    "Fémáruk és szerszámok": "Fémek és fémáruk",
    "Gépek és mechanikus berendezések": "Gépek, közlekedési eszközök és műszerek",
    "Elektromos gépek és berendezések": "Gépek, közlekedési eszközök és műszerek",
    "Vasúti és közúti járművek": "Gépek, közlekedési eszközök és műszerek",
    "Légi járművek és hajók": "Gépek, közlekedési eszközök és műszerek",
    "Optikai, mérő- és orvosi műszerek": "Gépek, közlekedési eszközök és műszerek",
    "Órák és hangszerek": "Gépek, közlekedési eszközök és műszerek",
    "Fegyverek és lőszerek": "Egyéb termékek",
    "Bútorok, játékok és feldolgozott áruk": "Egyéb termékek",
    "Művészeti, bizalmas és egyéb termékadatok": "Egyéb termékek",
}

_TOP_LEVEL_ORDER = (
    "Állati és növényi termékek",
    "Élelmiszerek, italok és dohány",
    "Ásványi termékek",
    "Vegyi, műanyag- és gumiáruk",
    "Bőr- és szőrmeáruk",
    "Fa-, papír- és nyomdaipari termékek",
    "Textil- és ruházati termékek",
    "Lábbeli és kapcsolódó áruk",
    "Kő-, üveg- és kerámiatermékek",
    "Nemesfémek és drágakövek",
    "Fémek és fémáruk",
    "Gépek, közlekedési eszközök és műszerek",
    "Egyéb termékek",
)

TAXONOMY_LEVELS = ("Felső szint", "Középszint", "Részletes (HS2)")


def product_categories(level):
    """Return display labels in the selected taxonomy level."""
    if level == "Felső szint":
        return list(_TOP_LEVEL_ORDER)
    if level == "Középszint":
        return list(_SECOND_LEVEL_GROUPS)
    if level == "Részletes (HS2)":
        codes = [code for code in HS2_NAMES if code not in {"00", "TOTAL"}]
        codes.append("00")
        return [HS2_NAMES[code] for code in codes]
    raise ValueError(f"Unknown product taxonomy level: {level}")


def product_category_names(level):
    """Map product codes to display names at the selected level."""
    if level == "Részletes (HS2)":
        return {code: name for code, name in HS2_NAMES.items() if code != "TOTAL"}

    names = {}
    groups = _SECOND_LEVEL_GROUPS
    if level == "Felső szint":
        groups = {
            top: tuple(
                code
                for second, codes in _SECOND_LEVEL_GROUPS.items()
                if _SECOND_TO_TOP[second] == top
                for code in codes
            )
            for top in _TOP_LEVEL_ORDER
        }
    elif level != "Középszint":
        raise ValueError(f"Unknown product taxonomy level: {level}")

    for label, codes in groups.items():
        names.update({code: label for code in codes})
    return names


def product_codes_for_categories(level, selected_categories):
    """Expand selected display categories to their underlying HS2 codes."""
    names = product_category_names(level)
    return {
        code
        for code, label in names.items()
        if label in selected_categories
    }


def map_product_categories(df, level, source_column="product"):
    """Add a display category column without changing the source product codes."""
    names = product_category_names(level)
    result = df.copy()
    result["termekkategoria"] = result[source_column].map(names)
    return result
