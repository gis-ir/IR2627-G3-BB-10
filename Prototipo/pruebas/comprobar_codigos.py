"""Comprueba que todos los códigos de trazabilidad que muestra el prototipo
(«Mostrar trazabilidad») existen en el proyecto Proteus (ERS y DAS).
Uso, desde la raíz del repositorio:  python3 Prototipo/pruebas/comprobar_codigos.py"""
import pathlib, re, sys, xml.etree.ElementTree as ET
RAIZ = pathlib.Path(__file__).resolve().parents[2]
OBJ = RAIZ / 'ESN-Documentation' / 'objects'
HTML = RAIZ / 'Prototipo' / 'SIGESN_prototipo.html'
codigos = {}
for f in OBJ.glob('*.xml'):
    r = ET.parse(f).getroot()
    for p in r.iter('codeProperty'):
        c = ''.join((x.text or '') for x in p)
        n = r.find(".//stringProperty[@name=':Proteus-name']")
        codigos[c] = n.text if n is not None else ''
usados = sorted(set(re.findall(r"tr\('([A-Z]+-\d{3})'\)", HTML.read_text(encoding='utf-8'))))
faltan = [c for c in usados if c not in codigos]
for c in usados:
    print(f"{'✔' if c in codigos else '✘'} {c:10} {codigos.get(c, 'NO EXISTE EN LA ERS/DAS')}")
print(f"\n{len(usados)} códigos usados en el prototipo, {len(faltan)} inexistentes.")
sys.exit(1 if faltan else 0)
