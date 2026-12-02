"""Reproduce the second wave of curated CSV snapshots from their cited upstream files.

Run with the directory containing the downloaded files named in SOURCES:

    python problems/prepare_more_seeds.py DOWNLOADS ufg/data/sources

This preparation step needs RDKit (molecular descriptors), openpyxl (CDC and NREL
spreadsheets) and xlrd (the UCI concrete workbook). The app itself never imports them: the installed catalog reads only the
committed CSV snapshots, pinned by their SHA-256 digests.
"""

import argparse
import csv
import hashlib
import io
import math
from pathlib import Path
import re
import zipfile


SOURCES = {
    "delaney.csv": "https://deepchemdata.s3-us-west-1.amazonaws.com/datasets/delaney-processed.csv",
    "sampl.csv": "https://deepchemdata.s3-us-west-1.amazonaws.com/datasets/SAMPL.csv",
    "qm9.csv": "https://deepchemdata.s3-us-west-1.amazonaws.com/datasets/qm9.csv",
    "nubase.txt": "https://www-nds.iaea.org/amdc/ame2020/nubase_4.mas20.txt",
    "rct1.txt": "https://www-nds.iaea.org/amdc/ame2020/rct1.mas20.txt",
    "nist_ie.csv": ("https://physics.nist.gov/cgi-bin/ASD/ie.pl?spectra=H-Ds&units=1&format=2&order=0"
                    "&at_num_out=on&sp_name_out=on&ion_charge_out=on&el_name_out=on&seq_out=on&shells_out=on"
                    "&conf_out=on&level_out=on&ion_conf_out=on&e_out=0&unc_out=on&biblio=on&submit=Retrieve+Data"),
    "owid_le_gdp.csv": ("https://ourworldindata.org/grapher/life-expectancy-vs-gdp-per-capita.csv"
                        "?v=1&csvType=full&useColumnShortNames=true"),
    "ptbxl_db.csv": "https://physionet.org/files/ptb-xl/1.0.3/ptbxl_database.csv",
    "12sl.csv": "https://physionet.org/files/ptb-xl-plus/1.0.1/features/12sl_features.csv",
    "cdc/74-02-TNN.xlsx": "https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Publications/NVSR/74-02/TableNN.xlsx",
    "calisol.csv": "https://raw.githubusercontent.com/Pele0599/CALiSol-23/main/CALiSol-23%20Dataset.csv",
    "obelix_all.csv": "https://raw.githubusercontent.com/NRC-Mila/OBELiX/main/data/downloads/all.csv",
    "bfd.xlsx": ("https://www.nlr.gov/media/docs/libraries/tsdc/"
                 "battery-failure-databank-revision2-feb24.xlsx?sfvrsn=7b7f89_1"),
    "concrete.zip": "https://archive.ics.uci.edu/static/public/165/concrete+compressive+strength.zip",
    "unrate.csv": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=UNRATE",
    "gdpc1.csv": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=GDPC1",
    "records.html": "https://en.wikipedia.org/api/rest_v1/page/html/List_of_world_records_in_athletics",
    "amniote.zip": "https://ndownloader.figshare.com/files/8067269",
    "energy.zip": "https://archive.ics.uci.edu/static/public/242/energy+efficiency.zip",
    "airfoil.zip": "https://archive.ics.uci.edu/static/public/291/airfoil+self+noise.zip",
    "vehicles.zip": "https://www.fueleconomy.gov/feg/epadata/vehicles.csv.zip",
    "books/ID.txt": "https://aleph.pglaf.org/ (Project Gutenberg mirror), IDs in BOOKS",
}

# Public-domain classics from Project Gutenberg, by ebook number.
BOOKS = [1342, 84, 11, 1661, 2701, 98, 1400, 345, 174, 76, 74, 1260, 768, 158, 161, 2600, 1184, 135, 120, 43,
         219, 5200, 2554, 46, 4300, 64317, 2591, 1232, 3207, 1497, 6130, 1727, 36, 35, 55, 514, 1998, 2814, 244,
         215, 113, 1952, 16328, 1080, 1250]


def _bucket(text, modulus):
    return int(hashlib.sha256(text.encode()).hexdigest(), 16) % modulus


def _scaffold(mol, heavy):
    from rdkit.Chem.Scaffolds import MurckoScaffold
    scaffold = MurckoScaffold.MurckoScaffoldSmiles(mol=mol)
    # Acyclic molecules share an empty scaffold; spread them by size instead.
    return scaffold or f"acyclic-{heavy}"


def esol(path):
    from rdkit import Chem
    from rdkit.Chem import Crippen, Descriptors, Lipinski
    with path.open(newline="", encoding="utf-8") as file:
        for index, row in enumerate(csv.DictReader(file)):
            mol = Chem.MolFromSmiles(row["smiles"].strip())
            if mol is None:
                continue
            heavy = mol.GetNumHeavyAtoms()
            aromatic = sum(atom.GetIsAromatic() for atom in mol.GetAtoms()) / heavy
            yield (f"esol-{index:04d}", _scaffold(mol, heavy), round(Crippen.MolLogP(mol), 4),
                   round(Descriptors.MolWt(mol), 3), Lipinski.NumRotatableBonds(mol), round(aromatic, 4),
                   row["measured log solubility in mols per litre"])


def freesolv(path):
    from rdkit import Chem
    from rdkit.Chem import Crippen, Descriptors, Lipinski, rdMolDescriptors
    with path.open(newline="", encoding="utf-8") as file:
        for index, row in enumerate(csv.DictReader(file)):
            mol = Chem.MolFromSmiles(row["smiles"])
            if mol is None:
                continue
            heavy = mol.GetNumHeavyAtoms()
            yield (f"freesolv-{index:03d}", _scaffold(mol, heavy), round(Crippen.MolLogP(mol), 4),
                   round(rdMolDescriptors.CalcTPSA(mol), 3), Lipinski.NumHDonors(mol), Lipinski.NumHAcceptors(mol),
                   heavy, row["expt"])


def qm9(path):
    from rdkit import Chem
    with path.open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            # A deterministic seventh of the 134k molecules keeps the snapshot small.
            if _bucket(row["mol_id"], 7):
                continue
            mol = Chem.MolFromSmiles(row["smiles"])
            if mol is None:
                continue
            mol = Chem.AddHs(mol)
            counts = {symbol: 0 for symbol in "CHNOF"}
            for atom in mol.GetAtoms():
                counts[atom.GetSymbol()] += 1
            rings = mol.GetRingInfo().NumRings()
            formula = "".join(f"{k}{v}" for k, v in counts.items() if v)
            yield (row["mol_id"], formula, counts["C"], counts["H"], counts["N"], counts["O"], counts["F"],
                   rings, row["alpha"])


def _nubase_seconds(value, unit):
    scale = {"ys": 1e-24, "zs": 1e-21, "as": 1e-18, "fs": 1e-15, "ps": 1e-12, "ns": 1e-9, "us": 1e-6,
             "ms": 1e-3, "s": 1, "m": 60, "h": 3600, "d": 86400, "y": 31556926, "ky": 31556926e3,
             "My": 31556926e6, "Gy": 31556926e9, "Ty": 31556926e12, "Py": 31556926e15, "Ey": 31556926e18,
             "Zy": 31556926e21, "Yy": 31556926e24}
    return float(value) * scale[unit]


def alpha_decay(nubase, rct):
    # AME2020 reaction file 1: Q(alpha) in keV; '#' marks estimates, '*' not calculable.
    q_alpha = {}
    for line in rct.read_text(encoding="ascii").splitlines():
        if len(line) < 100 or not line[1:4].strip().isdigit() or not line[8:11].strip().isdigit():
            continue
        a, z, field = int(line[1:4]), int(line[8:11]), line[56:70]
        if "#" in field or "*" in field or not field.strip():
            continue
        q_alpha[(a, z)] = float(field) / 1000
    for line in nubase.read_text(encoding="ascii").splitlines():
        if line.startswith("#") or len(line) < 120 or line[7] != "0":
            continue  # ground states only
        a, z = int(line[0:3]), int(line[4:7])
        half, unit, modes = line[69:78].strip(), line[78:80].strip(), line[119:209]
        if "#" in half or not re.fullmatch(r"[0-9.]+", half.replace("<", "").replace(">", "")) or half != half.strip("<>"):
            continue
        branch = re.search(r"(?:^|;)\s*A\s*[=~]\s*([0-9.]+(?:e[-+]?[0-9]+)?)", modes)
        if not branch or (a, z) not in q_alpha or float(branch.group(1)) <= 0:
            continue
        partial = _nubase_seconds(half, unit) / (float(branch.group(1)) / 100)
        q = q_alpha[(a, z)]
        if q > 0:
            element = re.sub(r"[0-9]", "", line[11:16]).strip()
            yield (f"{element}-{a}", str(z), z, a - z, round(q, 4), f"{partial:.6g}")


def ionization(path):
    def clean(text):
        return text.strip().removeprefix("=").strip('"')
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.reader(file)
        next(reader)
        for row in reader:
            if len(row) < 13:
                continue
            z, charge, shells = int(clean(row[0])), int(clean(row[2]) or 0), clean(row[5])
            prefix, energy = clean(row[9]), clean(row[10])
            if prefix == "[" or not energy or not shells:
                continue  # semi-empirical extrapolations are left out
            outer = re.match(r"(\d+)([spdf])", shells.split(".")[-1])
            if not outer:
                continue
            yield (f"Z{z}-q{charge}", str(z), z, z - charge, int(outer.group(1)), "spdf".index(outer.group(2)),
                   float(re.sub(r"[^0-9.]", "", energy)))


def preston(path):
    with path.open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            code, year = row["code"], int(row["year"])
            if not code or code.startswith("OWID") or year % 10 or not 1960 <= year <= 2010:
                continue
            if row["life_expectancy_0"] and row["gdp_per_capita"]:
                yield (f"{code}-{year}", code, year, float(row["gdp_per_capita"]), float(row["life_expectancy_0"]))
    # 2019 closes the series before the pandemic years.
    with path.open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            code = row["code"]
            if code and not code.startswith("OWID") and row["year"] == "2019" and row["life_expectancy_0"] and row["gdp_per_capita"]:
                yield (f"{code}-2019", code, 2019, float(row["gdp_per_capita"]), float(row["life_expectancy_0"]))


def qt_interval(database, features):
    import ast
    people = {}
    with database.open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            codes = ast.literal_eval(row["scp_codes"])
            # Normal ECGs in sinus rhythm without pacing.
            if codes.get("NORM", 0) == 100 and "SR" in codes and not row["pacemaker"] and row["age"] and float(row["age"]) < 120:
                people[row["ecg_id"]] = (row["patient_id"], float(row["age"]), int(row["sex"]))
    with features.open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            ident = str(int(float(row["ecg_id"])))
            if ident not in people or not row["RR_Mean_Global"] or not row["QT_Int_Global"]:
                continue
            patient, age, sex = people[ident]
            rr, qt = float(row["RR_Mean_Global"]), float(row["QT_Int_Global"])
            if 300 <= rr <= 2000 and 200 <= qt <= 650:
                yield (f"ecg-{ident}", str(int(float(patient))), rr, age, 1 - sex, qt)


def mortality(folder):
    import openpyxl
    tables = {5: ("hispanic", 0), 6: ("hispanic", 1), 8: ("aian", 0), 9: ("aian", 1), 11: ("asian", 0),
              12: ("asian", 1), 14: ("black", 0), 15: ("black", 1), 17: ("white", 0), 18: ("white", 1)}
    for number, (population, female) in tables.items():
        sheet = openpyxl.load_workbook(folder / f"74-02-T{number:02d}.xlsx", read_only=True).active
        rows = list(sheet.iter_rows(min_row=4, values_only=True))
        birth = rows[0][6]  # life expectancy at birth of this population, ex at age 0
        for row in rows:
            label, qx = row[0], row[1]
            match = re.match(r"(\d+)\D+(\d+)$", str(label or "").strip())
            if match and isinstance(qx, (int, float)) and qx > 0:
                age = int(match.group(1))
                sex = "female" if female else "male"
                yield (f"{population}-{sex}-{age:03d}", f"{population}-{sex}", age, female, round(birth, 3), f"{qx:.6g}")


def electrolytes(path):
    carbonates = ["EC", "PC", "DMC", "EMC", "DEC"]
    with path.open(newline="", encoding="utf-8-sig") as file:
        for index, row in enumerate(csv.DictReader(file)):
            if row["salt"].strip() != "LiPF6" or row["c units"] != "mol/kg" or row["solvent ratio type"] != "w":
                continue
            # This source reports values about 80 times below every other article at the same
            # composition, temperature and molality: a unit inconsistency, so it is left out.
            if row["doi"] == "10.1007/s10008-002-0300-9":
                continue
            share = [float(row[s]) for s in carbonates]
            k, c, t = row["k"], float(row["c"]), float(row["T"])
            if abs(sum(share) - 1) > .02 or not k or not float(k) > 0 or c <= 0:
                continue
            blend = "-".join(f"{s}{round(100 * x)}" for s, x in zip(carbonates, share) if x)
            yield (f"calisol-{index:05d}", blend, round(c, 5), round(t, 3), *(round(x, 4) for x in share), float(k))


def _formula(text):
    return {el: float(n or 1) for el, n in re.findall(r"([A-Z][a-z]?)([0-9.]*)", text)}


def solid_electrolytes(path):
    with path.open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            try:
                a, b, c = (float(row[k]) for k in "abc")
                al, be, ga = (math.radians(float(row[k])) for k in ("alpha", "beta", "gamma"))
                z, sigma = float(row["Z"]), float(row["Ionic conductivity (S cm-1)"])
            except ValueError:
                continue
            counts = _formula(row["True Composition"] or row["Reduced Composition"])
            atoms = sum(counts.values())
            volume = a * b * c * math.sqrt(1 - math.cos(al)**2 - math.cos(be)**2 - math.cos(ga)**2
                                           + 2 * math.cos(al) * math.cos(be) * math.cos(ga))
            if sigma <= 0 or atoms <= 0 or z <= 0 or "Li" not in counts:
                continue
            share = lambda els: sum(counts.get(e, 0) for e in els) / atoms
            yield (row["ID"], row["Family"] or "other", round(share(["Li"]), 4), round(volume / (z * atoms), 4),
                   round(share(["S", "Se", "Te"]), 4), round(share(["F", "Cl", "Br", "I"]), 4), f"{sigma:.6g}")


def thermal_runaway(path):
    import openpyxl
    sheet = openpyxl.load_workbook(path, read_only=True, data_only=True)["Battery Failure Databank"]
    rows = sheet.iter_rows(values_only=True)
    header = list(next(rows))
    col = {name: i for i, name in enumerate(header)}
    for row in rows:
        values = [row[col[k]] for k in ("Cell-Energy-Wh", "Pre-Test-Cell-Open-Circuit-Voltage-V",
                                        "Pre-Test-Cell-Mass-g", "Corrected-Total-Energy-Yield-kJ")]
        if row[col["Test-ID"]] and all(isinstance(v, (int, float)) and v > 0 for v in values):
            energy, ocv, mass, heat = values
            yield (row[col["Test-ID"]], row[col["Cell-Description"]], round(energy, 4), round(ocv, 4),
                   round(mass, 4), round(heat, 4))


def concrete(path):
    import xlrd
    with zipfile.ZipFile(path) as archive:
        book = xlrd.open_workbook(file_contents=archive.read("Concrete_Data.xls"))
    sheet = book.sheet_by_index(0)
    for index in range(1, sheet.nrows):
        values = [float(v) for v in sheet.row_values(index)]
        # The same mix tested at several ages forms one group.
        mix = "-".join(f"{v:g}" for v in values[:7])
        yield (f"mix-{index:04d}", mix, *(round(v, 3) for v in values))


def okun(unemployment, output):
    monthly = {}
    with unemployment.open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            year, month = map(int, row["observation_date"][:7].split("-"))
            if row["UNRATE"]:  # a quarter with a missing month is left out below
                monthly.setdefault((year, (month - 1) // 3), []).append(float(row["UNRATE"]))
    rate = {q: sum(v) / len(v) for q, v in monthly.items() if len(v) == 3}
    gdp = {}
    with output.open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            year, month = map(int, row["observation_date"][:7].split("-"))
            gdp[(year, (month - 1) // 3)] = float(row["GDPC1"])
    for (year, quarter), level in sorted(gdp.items()):
        previous = (year, quarter - 1) if quarter else (year - 1, 3)
        if previous in gdp and (year, quarter) in rate and previous in rate and year <= 2025:
            growth = 100 * ((level / gdp[previous]) ** 4 - 1)
            yield (f"{year}Q{quarter + 1}", str(year), round(growth, 4), round(rate[(year, quarter)] - rate[previous], 4))


def running_records(path):
    from html.parser import HTMLParser

    class Tables(HTMLParser):
        def __init__(self):
            super().__init__(); self.tables, self.row, self.cell = [], None, None
        def handle_starttag(self, tag, attrs):
            if tag == "table": self.tables.append([])
            if tag == "tr" and self.tables: self.row = []
            if tag in ("td", "th") and self.row is not None: self.cell = ""
        def handle_endtag(self, tag):
            if tag in ("td", "th") and self.cell is not None:
                self.row.append(re.sub(r"\s+", " ", self.cell).strip()); self.cell = None
            if tag == "tr" and self.row is not None: self.tables[-1].append(self.row); self.row = None
        def handle_data(self, data):
            if self.cell is not None: self.cell += data

    distances = {"100 m": 100, "200 m": 200, "400 m": 400, "800 m": 800, "1000 m": 1000, "1500 m": 1500,
                 "Mile": 1609.344, "2000 m": 2000, "3000 m": 3000, "5000 m": 5000, "10,000 m": 10000,
                 "Half marathon": 21097.5, "Marathon": 42195}
    parser = Tables()
    parser.feed(path.read_text(encoding="utf-8"))
    # The first two tables are the senior men's and women's world records.
    for female, table in enumerate(parser.tables[:2]):
        for row in table:
            event = re.sub(r"\[[^\]]*\]", "", row[0] if row else "").strip()
            if event not in distances or len(row) < 2:
                continue
            mark = row[1].replace(" ", "")
            parts = [float(x) for x in re.findall(r"[0-9.]+", mark)]
            seconds = sum(v * 60 ** k for k, v in enumerate(reversed(parts)))
            yield (f"{'women' if female else 'men'}-{event.replace(' ', '-').replace(',', '')}", event, distances[event], female, seconds)


def _amniote(path):
    with zipfile.ZipFile(path) as archive:
        text = archive.read("Data_Files/Amniote_Database_Aug_2015.csv").decode("latin-1")
    for row in csv.DictReader(io.StringIO(text)):
        value = lambda k: float(row[k]) if row[k] not in ("", "-999") and float(row[k]) > 0 else None
        yield row, value


def bird_eggs(path):
    for row, value in _amniote(path):
        mass = value("female_body_mass_g") or value("adult_body_mass_g")
        egg, clutch = value("egg_mass_g"), value("litter_or_clutch_size_n")
        if row["class"] == "Aves" and mass and egg and clutch:
            yield (f"{row['genus']}-{row['species']}", row["family"], mass, clutch, egg)


def incubation(path):
    for row, value in _amniote(path):
        egg, days = value("egg_mass_g"), value("incubation_d")
        if row["class"] in ("Aves", "Reptilia") and egg and days:
            yield (f"{row['genus']}-{row['species']}", row["family"], egg, int(row["class"] == "Reptilia"), days)


def _book_words(path):
    text = path.read_text(encoding="utf-8", errors="ignore")
    start, end = text.find("*** START OF"), text.find("*** END OF")
    if start >= 0:
        text = text[text.find("\n", start) + 1:end if end > start else None]
    return re.findall(r"[a-z]+(?:'[a-z]+)?", text.lower())


def heaps(folder):
    for book in BOOKS:
        words = _book_words(folder / f"{book}.txt")
        seen, marks = set(), {int(1000 * 2 ** (k / 2)) for k in range(40)}
        for n, word in enumerate(words, 1):
            seen.add(word)
            if n in marks:
                yield (f"pg{book}-{n}", f"pg{book}", n, len(seen))


def zipf_words(folder):
    from collections import Counter
    ranks = sorted({int(round(10 ** (k / 8))) for k in range(0, 29)})
    for book in BOOKS:
        words = _book_words(folder / f"{book}.txt")
        counts = sorted(Counter(words).values(), reverse=True)
        for rank in ranks:
            if rank <= len(counts):
                yield (f"pg{book}-r{rank}", f"pg{book}", rank, len(words), counts[rank - 1] / len(words))


def building_heat(path):
    import openpyxl
    with zipfile.ZipFile(path) as archive:
        sheet = openpyxl.load_workbook(io.BytesIO(archive.read("ENB2012_data.xlsx")), read_only=True).active
    for index, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), 1):
        if row[0] is None:
            continue
        x = [float(v) for v in row[:9]]
        # Each building shape (relative compactness) is one group.
        yield (f"building-{index:03d}", f"shape-{x[0]:.2f}", *x)


def airfoil(path):
    with zipfile.ZipFile(path) as archive:
        lines = archive.read("airfoil_self_noise.dat").decode("ascii").split("\n")
    for index, line in enumerate(lines, 1):
        if line.strip():
            f, angle, chord, velocity, thickness, spl = map(float, line.split())
            yield (f"airfoil-{index:04d}", f"{chord}-{velocity}-{angle}", f, angle, chord, velocity, thickness, spl)


def fuel_economy(path):
    with zipfile.ZipFile(path) as archive:
        text = archive.read("vehicles.csv").decode("latin-1")
    for row in csv.DictReader(io.StringIO(text)):
        if row["fuelType"] not in ("Regular", "Premium", "Midgrade") or row["atvType"]:
            continue
        if not re.fullmatch(r"[0-9.]+", row["displ"] or "") or not re.fullmatch(r"[0-9]+", row["cylinders"] or ""):
            continue  # electric and incomplete records
        mpg, displ, cylinders, year = float(row["comb08"] or 0), float(row["displ"]), float(row["cylinders"]), int(row["year"])
        if mpg > 0 and displ > 0 and cylinders > 0 and year <= 2026:
            yield (f"epa-{row['id']}", row["make"], displ, cylinders, year, mpg)


def prepare(source, output):
    datasets = {
        "esol.csv": (["logp", "mw", "rotatable", "aromatic", "logs"], esol(source / "delaney.csv")),
        "freesolv.csv": (["logp", "tpsa", "donors", "acceptors", "heavy", "dg"], freesolv(source / "sampl.csv")),
        "qm9-polarizability.csv": (["c", "h", "n", "o", "f", "rings", "alpha"], qm9(source / "qm9.csv")),
        "alpha-decay.csv": (["Z", "N", "Q", "half_life"], alpha_decay(source / "nubase.txt", source / "rct1.txt")),
        "ionization.csv": (["Z", "electrons", "n", "l", "energy"], ionization(source / "nist_ie.csv")),
        "preston.csv": (["year", "gdp", "life"], preston(source / "owid_le_gdp.csv")),
        "qt-interval.csv": (["rr", "age", "female", "qt"], qt_interval(source / "ptbxl_db.csv", source / "12sl.csv")),
        "us-mortality.csv": (["age", "female", "e0", "qx"], mortality(source / "cdc")),
        "electrolyte-conductivity.csv": (["c", "T", "ec", "pc", "dmc", "emc", "dec", "k"], electrolytes(source / "calisol.csv")),
        "solid-electrolytes.csv": (["li", "volume", "chalcogen", "halogen", "sigma"], solid_electrolytes(source / "obelix_all.csv")),
        "thermal-runaway.csv": (["energy", "ocv", "mass", "heat"], thermal_runaway(source / "bfd.xlsx")),
        "concrete.csv": (["cement", "slag", "ash", "water", "superplasticizer", "coarse", "fine", "age", "strength"],
                         concrete(source / "concrete.zip")),
        "okun.csv": (["growth", "change"], okun(source / "unrate.csv", source / "gdpc1.csv")),
        "running-records.csv": (["distance", "female", "time"], running_records(source / "records.html")),
        "bird-eggs.csv": (["mass", "clutch", "egg"], bird_eggs(source / "amniote.zip")),
        "incubation.csv": (["egg", "reptile", "days"], incubation(source / "amniote.zip")),
        "heaps.csv": (["tokens", "vocabulary"], heaps(source / "books")),
        "zipf-words.csv": (["rank", "tokens", "share"], zipf_words(source / "books")),
        "building-heat.csv": (["compactness", "surface", "wall", "roof", "height", "orientation", "glazing", "glazing_layout", "heating"],
                              building_heat(source / "energy.zip")),
        "airfoil-noise.csv": (["frequency", "angle", "chord", "velocity", "thickness", "spl"], airfoil(source / "airfoil.zip")),
        "fuel-economy.csv": (["displacement", "cylinders", "year", "mpg"], fuel_economy(source / "vehicles.zip")),
    }
    for name, (columns, rows) in datasets.items():
        with (output / name).open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(["id", "group", *columns])
            writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("downloads", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    prepare(args.downloads, args.output)
