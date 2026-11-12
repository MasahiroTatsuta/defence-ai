"""Read the exact qualified Source531 notebook templates; no launch here."""
import ast
from common import ROOT
PARENT=ROOT/'experiments/2026-11-06_v120-native-source'
def template(name):
 tree=ast.parse((PARENT/'build.py').read_text())
 return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))
