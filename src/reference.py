# -*- coding: utf-8 -*-
"""Referencia tablak: orszagok, HS2, kontinensek, aggregatumok.
COMEXT partnerkodok: GR = Gorogorszag, GB = Egyesult Kiralysag, XS = Szerbia.
"""

# Nyers orszagok (aggregatumok nelkul). HU-t nem partnerkent kerjuk.
PARTNER_CODES = [
    "AD","AE","AF","AG","AI","AL","AM","AN","AO","AQ","AR","AS","AT","AU","AW",
    "AZ","BA","BB","BD","BE","BF","BG","BH","BI","BJ","BL","BM","BN",
    "BO","BQ","BR","BS","BT","BV","BW","BY","BZ","CA","CC","CD","CF","CG",
    "CH","CI","CK","CL","CM","CN","CO","CR","CU","CV","CW","CX","CY","CZ",
    "DE","DJ","DK","DM","DO","DZ","EC","EE","EG","EH","ER","ES","ET","FI",
    "FJ","FK","FM","FO","FR","GA","GB","GD","GE","GH","GI","GL","GM",
    "GN","GQ","GR","GS","GT","GU","GW","GY","HK","HM","HN","HR","HT","ID",
    "IE","IL","IN","IO","IQ","IR","IS","IT","JM","JO","JP","KE",
    "KG","KH","KI","KM","KN","KP","KR","KW","KY","KZ","LA","LB","LC","LI",
    "LK","LR","LS","LT","LU","LV","LY","MA","MD","ME","MG","MH",
    "MK","ML","MM","MN","MO","MP","MQ","MR","MS","MT","MU","MV","MW","MX",
    "MY","MZ","NA","NC","NE","NF","NG","NI","NL","NO","NP","NR","NU","NZ",
    "OM","PA","PE","PF","PG","PH","PK","PL","PM","PN","PS","PT","PW",
    "PY","QA","RE","RO","RU","RW","SA","SB","SC","SD","SE","SG","SH",
    "SI","SJ","SK","SL","SM","SN","SO","SR","SS","ST","SV","SX","SY","SZ",
    "TC","TD","TF","TG","TH","TJ","TK","TL","TM","TN","TO","TR","TT","TV",
    "TW","TZ","UA","UG","UM","US","UY","UZ","VA","VC","VE","VG","VI","VN",
    "VU","WF","WS","XC","XK","XL","XS","YE","YT","ZA","ZM","ZW",
]
# AN is retained because COMEXT still has Hungarian observations for it in 2010+.

COUNTRY_NAMES = {
    "AD": "Andorra", "AE": "Egyesült Arab Emírségek", "AF": "Afganisztán",
    "AG": "Antigua és Barbuda", "AL": "Albánia", "AM": "Örményország",
    "AN": "Holland Antillák",
    "AO": "Angola", "AR": "Argentína", "AS": "Amerikai Szamoa",
    "AT": "Ausztria", "AU": "Ausztrália", "AW": "Aruba",
    "AZ": "Azerbajdzsán", "BA": "Bosznia-Hercegovina", "BB": "Barbados",
    "BD": "Banglades", "BE": "Belgium", "BF": "Burkina Faso", "BG": "Bulgária",
    "BH": "Bahrein", "BI": "Burundi", "BJ": "Benin", "BM": "Bermuda",
    "BN": "Brunei", "BO": "Bolívia", "BQ": "Bonaire", "BR": "Brazília",
    "BS": "Bahama-szigetek", "BT": "Bhután", "BW": "Botswana",
    "BY": "Fehéroroszország", "BZ": "Belize", "CA": "Kanada",
    "CC": "Kókusz-szigetek", "CD": "Kongói Demokratikus Köztársaság",
    "CF": "Közép-afrikai Köztársaság", "CG": "Kongói Köztársaság",
    "CH": "Svájc", "CI": "Elefántcsontpart", "CK": "Cook-szigetek",
    "CL": "Chile", "CM": "Kamerun", "CN": "Kína", "CO": "Kolumbia",
    "CR": "Costa Rica", "CU": "Kuba", "CV": "Zöld-foki Köztársaság",
    "CW": "Curaçao", "CY": "Ciprus", "CZ": "Csehország",
    "DE": "Németország", "DJ": "Dzsibuti", "DK": "Dánia", "DM": "Dominika",
    "DO": "Dominikai Köztársaság", "DZ": "Algéria", "EC": "Ecuador",
    "EE": "Észtország", "EG": "Egyiptom", "GR": "Görögország",
    "ER": "Eritrea", "ES": "Spanyolország", "ET": "Etiópia",
    "FI": "Finnország", "FJ": "Fidzsi", "FK": "Falkland-szigetek",
    "FM": "Mikronézia", "FO": "Feröer", "FR": "Franciaország",
    "GA": "Gabon", "GD": "Grenada", "GE": "Grúzia",
    "GH": "Ghána", "GI": "Gibraltár", "GL": "Grönland", "GM": "Gambia",
    "GN": "Guinea", "GQ": "Egyenlítői-Guinea", "GT": "Guatemala",
    "GU": "Guam", "GW": "Bissau-Guinea", "GY": "Guyana",
    "HK": "Hongkong", "HN": "Honduras", "HR": "Horvátország",
    "HT": "Haiti", "ID": "Indonézia", "IE": "Írország", "IL": "Izrael",
    "IN": "India", "IO": "Brit Indiai-óceáni Terület",
    "IQ": "Irak", "IR": "Irán", "IS": "Izland", "IT": "Olaszország",
    "JM": "Jamaica", "JO": "Jordánia", "JP": "Japán",
    "KE": "Kenya", "KG": "Kirgizisztán", "KH": "Kambodzsa",
    "KI": "Kiribati", "KM": "Comore-szigetek", "KN": "Saint Kitts és Nevis",
    "KP": "Észak-Korea", "KR": "Dél-Korea", "KW": "Kuvait",
    "KY": "Kajmán-szigetek", "KZ": "Kazahsztán", "LA": "Laosz",
    "LB": "Libanon", "LC": "Saint Lucia", "LI": "Liechtenstein",
    "LK": "Srí Lanka", "LR": "Libéria", "LS": "Lesotho",
    "LT": "Litvánia", "LU": "Luxemburg", "LV": "Lettország",
    "LY": "Líbia", "MA": "Marokkó", "MD": "Moldova",
    "ME": "Montenegró", "MG": "Madagaszkár",
    "MH": "Marshall-szigetek", "MK": "Észak-Macedónia", "ML": "Mali",
    "MM": "Mianmar", "MN": "Mongólia", "MO": "Makaó",
    "MP": "Északi-Mariana-szigetek", "MQ": "Martinique",
    "MR": "Mauritánia", "MS": "Montserrat", "MT": "Málta",
    "MU": "Mauritius", "MV": "Maldív-szigetek", "MW": "Malawi",
    "MX": "Mexikó", "MY": "Malajzia", "MZ": "Mozambik",
    "NA": "Namíbia", "NC": "Új-Kaledónia", "NE": "Niger",
    "NF": "Norfolk-sziget", "NG": "Nigéria", "NI": "Nicaragua",
    "NL": "Hollandia", "NO": "Norvégia", "NP": "Nepál", "NR": "Nauru",
    "NU": "Niue", "NZ": "Új-Zéland", "OM": "Omán", "PA": "Panama",
    "PE": "Peru", "PF": "Francia Polinézia", "PG": "Pápua Új-Guinea",
    "PH": "Fülöp-szigetek", "PK": "Pakisztán", "PL": "Lengyelország",
    "PM": "Saint-Pierre és Miquelon", "PN": "Pitcairn-szigetek",
    "PS": "Palesztina", "PT": "Portugália",
    "PW": "Palau", "PY": "Paraguay", "QA": "Katar", "RE": "Réunion",
    "RO": "Románia", "RU": "Oroszország",
    "RW": "Ruanda", "SA": "Szaúd-Arábia", "SB": "Salamon-szigetek",
    "SC": "Seychelle-szigetek", "SD": "Szudán", "SE": "Svédország",
    "SG": "Szingapúr", "SH": "Szent Ilona", "SI": "Szlovénia",
    "SJ": "Svalbard és Jan Mayen", "SK": "Szlovákia",
    "SL": "Sierra Leone", "SM": "San Marino", "SN": "Szenegál",
    "SO": "Szomália", "SR": "Suriname", "SS": "Dél-Szudán",
    "ST": "São Tomé és Príncipe", "SV": "Salvador",
    "SX": "Sint Maarten", "SY": "Szíria", "SZ": "Eswatini",
    "TC": "Turks- és Caicos-szigetek", "TD": "Csád", "TG": "Togo",
    "TH": "Thaiföld", "TJ": "Tádzsikisztán", "TK": "Tokelau",
    "TL": "Kelet-Timor", "TM": "Türkmenisztán", "TN": "Tunézia",
    "TO": "Tonga", "TR": "Törökország", "TT": "Trinidad és Tobago",
    "TV": "Tuvalu", "TW": "Tajvan", "TZ": "Tanzánia",
    "UA": "Ukrajna", "UG": "Uganda", "GB": "Egyesült Királyság",
    "US": "Egyesült Államok", "UY": "Uruguay", "UZ": "Üzbegisztán",
    "VA": "Vatikán", "VC": "Saint Vincent és a Grenadine-szigetek",
    "VE": "Venezuela", "VG": "Brit Virgin-szigetek",
    "VI": "Amerikai Virgin-szigetek", "VN": "Vietnám", "VU": "Vanuatu",
    "WF": "Wallis és Futuna", "WS": "Szamoa", "YE": "Jemen",
    "YT": "Mayotte", "ZA": "Dél-afrikai Köztársaság", "ZM": "Zambia",
    "ZW": "Zimbabwe", "HU": "Magyarország",
    "AI": "Anguilla", "AQ": "Antarktisz", "BL": "Saint-Barthélemy",
    "BV": "Bouvet-sziget", "CX": "Karácsony-sziget", "EH": "Nyugat-Szahara",
    "GS": "Déli-Georgia és Déli-Sandwich-szigetek", "HM": "Heard-sziget és McDonald-szigetek",
    "TF": "Francia Déli Területek", "UM": "Amerikai Csendes-óceáni-szigetek",
    "XC": "Ceuta", "XK": "Koszovó", "XL": "Melilla", "XS": "Szerbia",
}

# Kontinens besorolas - minden nyers partner pontosan egy kontinenshez tartozik
CONTINENT_MEMBERS = {
    "Európa": ["AD","AL","AT","BA","BE","BG","BY","CH","CY","CZ","DE","DK","EE","ES","FI","FO","FR","GB","GI","GR","HR","IE","IS","IT","LI","LT","LU","LV","MD","ME","MK","MT","NL","NO","PL","PT","RO","RU","SE","SI","SJ","SK","SM","UA","VA","XK","XS"],
    "Ázsia": ["AE","AF","AM","AZ","BH","BD","BN","BT","CN","GE","HK","ID","IL","IN","IO","IQ","IR","JO","JP","KG","KH","KP","KR","KW","KZ","LA","LB","LK","MM","MN","MO","MV","MY","NP","OM","PH","PK","PS","QA","SA","SG","SY","TH","TJ","TL","TM","TR","TW","UZ","VN","YE"],
    "Afrika": ["AO","BF","BI","BJ","BW","CD","CF","CG","CI","CM","CV","DJ","DZ","EG","EH","ER","ET","GA","GH","GM","GN","GQ","GW","KE","KM","LR","LS","LY","MA","MG","ML","MR","MU","MW","MZ","NA","NE","NG","RE","RW","SC","SD","SH","SL","SN","SO","SS","ST","SZ","TD","TG","TN","TZ","UG","XC","XL","YT","ZA","ZM","ZW"],
    "Észak-Amerika": ["AG","AI","AN","AS","AW","BB","BL","BM","BQ","BS","BZ","CA","CR","CU","CW","DM","DO","GD","GL","GT","HN","HT","JM","KN","KY","LC","MQ","MS","MX","NI","PA","PM","SV","SX","TC","TT","US","VC","VG","VI"],
    "Dél-Amerika": ["AR","BO","BR","CL","CO","EC","FK","GY","PE","PY","SR","UY","VE"],
    "Óceánia": ["AQ","AU","BV","CC","CK","CX","FJ","FM","GS","GU","HM","KI","MH","MP","NC","NF","NR","NU","NZ","PF","PG","PN","PW","SB","TF","TK","TO","TV","UM","VU","WF","WS"],
}

EU_MEMBERS_HU_NELKUL = ["AT","BE","BG","HR","CY","CZ","DK","EE","FI","FR","DE","GR","IE","IT","LV","LT","LU","MT","NL","PL","PT","RO","SK","SI","ES","SE"]
V4_HU_NELKUL = ["CZ","SK","PL"]
SZOMSZEDOK = ["AT","SK","UA","RO","XS","HR","SI"]

# Kulonleges partnerkodok (GEONOM Miscellaneous) - a WORLD TOTAL reszei, de nem orszagok.
# QP = nyilt tenger, QQ/QR/QS = keszletek (hajo / repulogep), QU/QV/QW = meg nem nevezett,
# QX/QY/QZ = kereskedelmi / katonai okbol meg nem nevezett. A QP / QQ / QU / QX kodok
# a COMEXT terjesztesben az extra-EU zonaba tartoznak.
SPECIAL_PARTNER_CODES = ["QP","QQ","QR","QS","QU","QV","QW","QX","QY","QZ"]
SPECIAL_PARTNER_NAMES = {
    "QP": "Nyílt tenger", "QQ": "Készletek (hajó / repülőgép)",
    "QR": "Készletek, EU-n belül", "QS": "Készletek, EU-n kívül",
    "QU": "Meg nem nevezett ország", "QV": "Meg nem nevezett ország, EU-n belül",
    "QW": "Meg nem nevezett ország, EU-n kívül",
    "QX": "Meg nem nevezett (kereskedelmi / katonai ok)",
    "QY": "Meg nem nevezett (kereskedelmi / katonai ok), EU-n belül",
    "QZ": "Meg nem nevezett (kereskedelmi / katonai ok), EU-n kívül",
}

# Minden, amit a COMEXT-bol le kell kerni: orszagok + kulonleges kodok.
FETCH_PARTNER_CODES = list(PARTNER_CODES) + list(SPECIAL_PARTNER_CODES)

# Special-code EU assignment: QR/QV/QY are explicitly intra-EU,
# QS/QW/QZ explicitly extra-EU, QP/QQ/QU/QX extra-EU zone.  They are
# part of the COMEXT world total (confidential/unspecified parking
# codes), so totals, EU/non-EU and the continent residual include
# them; only country rankings exclude them.
EU_SPECIAL_PARTNER_CODES = ["QR", "QV", "QY"]
NON_EU_SPECIAL_PARTNER_CODES = ["QP", "QQ", "QS", "QU", "QW", "QX", "QZ"]

AGGREGATES = {
    "Világ összesen": list(PARTNER_CODES) + list(SPECIAL_PARTNER_CODES),
    "Európai Unió": list(EU_MEMBERS_HU_NELKUL) + list(EU_SPECIAL_PARTNER_CODES),
    "EU-n kívüli országok": [c for c in FETCH_PARTNER_CODES
                             if c not in EU_MEMBERS_HU_NELKUL
                             and c not in EU_SPECIAL_PARTNER_CODES],
    "V4": list(V4_HU_NELKUL),
    "Szomszédos országok": list(SZOMSZEDOK),
    "Európa": list(CONTINENT_MEMBERS["Európa"]),
    "Ázsia": list(CONTINENT_MEMBERS["Ázsia"]),
    "Afrika": list(CONTINENT_MEMBERS["Afrika"]),
    "Észak-Amerika": list(CONTINENT_MEMBERS["Észak-Amerika"]),
    "Dél-Amerika": list(CONTINENT_MEMBERS["Dél-Amerika"]),
    "Óceánia": list(CONTINENT_MEMBERS["Óceánia"]),
    "Különleges partnerkódok": list(SPECIAL_PARTNER_CODES),
    # Continents (countries only) + this residual = Világ összesen.
    "Egyéb és nem részletezett országok": list(SPECIAL_PARTNER_CODES),
}

# HS2 fejezetek es a COMEXT bizalmas partneradat-osszesito kodja.
HS2_NAMES = {
    "00": "Bizalmas partneradatok összesen",
    "01": "Élő állatok", "02": "Hús és húsrészek", "03": "Halak, rákfélék",
    "04": "Tejtermékek, tojás, méz", "05": "Más állati termékek",
    "06": "Élő növények", "07": "Zöldségfélék", "08": "Gyümölcs, diófélék",
    "09": "Kávé, tea, fűszerek", "10": "Gabonafélék",
    "11": "Malomipari termékek", "12": "Olajos magvak",
    "13": "Sellak, mézga, gyanta", "14": "Növényi nyersanyagok",
    "15": "Zsír, olaj", "16": "Hús-, halkészítmények",
    "17": "Cukor, cukoráruk", "18": "Kakaó", "19": "Gabonaalapú készítmények",
    "20": "Zöldség-, gyümölcskészítmények", "21": "Különféle élelmiszerek",
    "22": "Italok, szesz, ecet", "23": "Élelmiszeripari melléktermékek",
    "24": "Dohány", "25": "Só, kén, kövek, cement",
    "26": "Ércek, salak, hamu", "27": "Ásványi tüzelőanyagok, olajok, áram",
    "28": "Szervetlen vegyi anyagok", "29": "Szerves vegyi anyagok",
    "30": "Gyógyszeripari termékek", "31": "Trágyázószerek",
    "32": "Cserző-, színezőanyagok", "33": "Illóolajok, illatszerek",
    "34": "Szappan, felületaktív anyagok", "35": "Albuminoid anyagok",
    "36": "Robbanóanyagok", "37": "Fényképészeti termékek",
    "38": "Különféle vegyipari termékek", "39": "Műanyagok",
    "40": "Gumi", "41": "Nyersbőr, kikészített bőr",
    "42": "Bőráruk", "43": "Szőrme", "44": "Fa, faipari termékek",
    "45": "Parafa", "46": "Szalmaáruk", "47": "Papíripari rostanyag",
    "48": "Papír, karton", "49": "Könyvek, újságok, képek",
    "50": "Selyem", "51": "Gyapjú, állati szőr",
    "52": "Pamut", "53": "Más növényi textilrostok",
    "54": "Szintetikus végtelen szálak", "55": "Szintetikus vágott szálak",
    "56": "Vatta, nemez, nem szőtt textília", "57": "Szőnyegek",
    "58": "Különleges szövetek", "59": "Bevont textíliák",
    "60": "Kötött, hurkolt kelmék", "61": "Ruházat, kötött",
    "62": "Ruházat, nem kötött", "63": "Más kész textiláruk",
    "64": "Lábbeli", "65": "Kalap, fejfedők",
    "66": "Esernyők, sétabotok", "67": "Toll, pehely, művirág, hajtermékek",
    "68": "Kő-, gipsz-, cementáruk", "69": "Kerámia",
    "70": "Üveg", "71": "Gyöngy, drágakő, nemesfém",
    "72": "Vas és acél", "73": "Vas-, acéláruk",
    "74": "Réz", "75": "Nikkel", "76": "Alumínium",
    "78": "Ólom", "79": "Cink", "80": "Ón",
    "81": "Más nem nemesfém", "82": "Szerszámok, késművesáruk",
    "83": "Különféle fémáruk", "84": "Gépek, mechanikus berendezések",
    "85": "Elektromos gépek, felszerelések", "86": "Vasúti járművek",
    "87": "Járművek", "88": "Légi járművek, űrhajók",
    "89": "Hajók, csónakok", "90": "Optikai, mérőműszerek",
    "91": "Órák", "92": "Hangszerek", "93": "Fegyverek, lőszerek",
    "94": "Bútor, matrac, előre gyártott épület", "95": "Játékok, sporteszközök",
    "96": "Különféle feldolgozott áruk",
    "97": "Művészeti tárgyak, régiségek", "99": "Egyéb termékek",
    "TOTAL": "Összes termék",
}

HS2_CODES = [f"{i:02d}" for i in range(1, 100) if i not in (77, 98)]
PRODUCT_CODES = ["TOTAL", "00"] + HS2_CODES
