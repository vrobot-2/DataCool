"""Step 1: screen a database of known chemicals for a two-phase immersion fluid.

Everything here is looked up (measured or published values), not simulated.
Run: sim/.env/python.exe sim/screen.py
"""
import csv
import math
from pathlib import Path

from chemicals import Tb, Tb_methods, Tm, T_flash, LFL, TWA, Carcinogen, GWP, ODP
from chemicals.identifiers import pubchem_db
import chemicals.permittivity as permittivity
from rdkit import Chem, RDLogger

from progress import report

RDLogger.DisableLog("rdApp.*")
OUT = Path(__file__).parent / "results"
OUT.mkdir(exist_ok=True)

TB_MIN, TB_MAX = 40.0, 65.0  # C. The OCP spec wants 45-55; kept wider so near misses are visible
# OECD 2021: a saturated carbon with >=2 F and no H, Cl, Br or I on it
PFAS = Chem.MolFromSmarts("[CX4;H0;!$(C[Cl,Br,I])](F)F")
# reactive, unstable or strongly toxic groups that rule a fluid out of a server tank
BAD = {k: Chem.MolFromSmarts(v) for k, v in {
    "acid halide": "[C,S](=O)[F,Cl,Br]", "N/S-halogen or N-oxide": "[N,S,O][F,Cl,Br]", "amine": "[NX3;!$(NC=O)]",
    "nitrile": "C#N", "isocyanate": "N=C=O", "nitroso/nitro/nitrite": "N=O", "aldehyde": "[CX3H1]=O", "thiol/sulfide": "[#16]",
    "epoxide": "C1OC1", "alkyne": "C#C", "allene": "C=C=C", "Si-halogen": "[Si][F,Cl,Br]", "alcohol/acid": "[OX2H]", "peroxide": "OO", "conjugated diene": "C=CC=C",
    "alkyl/vinyl bromide": "[#6]Br", "silane hydride": "[SiH,SiH2,SiH3]"}.items()}
ALLOWED = {"C", "H", "F", "Cl", "Br", "Si", "O", "N", "S"}


def look(fn, cas):
    try:
        v = fn(cas)
    except Exception:
        return None
    if isinstance(v, tuple):
        v = v[0]
    return v if v is None or isinstance(v, (str, dict)) or math.isfinite(v) else None


EPS = permittivity.permittivity_data_CRC
rows, seen, counts = [], set(), dict(with_tb=0, in_range=0, not_pfas=0)
pubchem_db.finish_loading() if hasattr(pubchem_db, "finish_loading") else None
everything = list(pubchem_db.CAS_index.values())
for n, m in enumerate(everything):
    if n % 500 == 0:
        report("Screening known chemicals", "looking up boiling points", n, len(everything), f"{len(rows)} in the boiling range so far")
    cas = m.CASs
    if cas in seen:
        continue
    seen.add(cas)
    # Measured sources only; the lookup also holds estimates and boiling points taken under vacuum.
    try:
        ts = [Tb(cas, method=k) for k in Tb_methods(cas) if k not in ("JOBACK", "WIKIDATA")]
    except Exception:
        continue
    if len(ts) < 2 or max(ts) - min(ts) > 4:
        continue
    tb = sorted(ts)[len(ts) // 2]
    counts["with_tb"] += 1
    if not TB_MIN <= tb - 273.15 <= TB_MAX:
        continue
    mol = Chem.MolFromSmiles(m.smiles) if m.smiles else None
    if mol is None or "." in m.smiles or Chem.GetFormalCharge(mol):
        continue
    if any(a.GetIsotope() for a in mol.GetAtoms()) or not {a.GetSymbol() for a in mol.GetAtoms()} <= ALLOWED:
        continue
    counts["in_range"] += 1
    pfas = mol.HasSubstructMatch(PFAS)
    counts["not_pfas"] += not pfas
    tf, tm, eps = look(T_flash, cas), look(Tm, cas), None
    if cas in EPS.index:
        r = EPS.loc[cas]
        eps = float(r["Permittivity"]) if math.isfinite(r["Permittivity"]) else None
    bad = [k for k, q in BAD.items() if mol.HasSubstructMatch(q)]
    if not any(a.GetSymbol() == 'C' for a in mol.GetAtoms()):
        bad.append('inorganic')
    carc = look(Carcinogen, cas)
    rows.append(dict(
        name=m.common_name, cas=cas, smiles=m.smiles, tb_c=round(tb - 273.15, 1), pfas=pfas, ruled_out="; ".join(bad),
        flash_c=None if tf is None else round(tf - 273.15, 1), lfl_pct=None if (l := look(LFL, cas)) is None else round(l * 100, 2),
        dielectric=None if eps is None else round(eps, 2), melt_c=None if tm is None else round(tm - 273.15, 1),
        gwp=look(GWP, cas), odp=look(ODP, cas), twa_ppm=look(TWA, cas),
        carcinogen="; ".join(f"{k}: {v}" for k, v in carc.items() if any(w in str(v).lower() for w in ("carcinogenic to humans (1)", "2a", "2b", "known", "reasonably"))) if isinstance(carc, dict) else None,
    ))

rows.sort(key=lambda r: (r["pfas"], r["dielectric"] is None, r["dielectric"] or 99))
with open(OUT / "screen.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
left = [r for r in rows if not r["pfas"] and not r["ruled_out"]]
print("chemicals in database", len(seen), counts, "after safety groups:", len(left))
for r in sorted(left, key=lambda r: r["tb_c"]):
    print(f"{r['name'][:30]:30} Tb {r['tb_c']:5} flash {r['flash_c']} eps {r['dielectric']} gwp {r['gwp']} odp {r['odp']} twa {r['twa_ppm']} {'CARC' if r['carcinogen'] else ''} {r['smiles']}")
