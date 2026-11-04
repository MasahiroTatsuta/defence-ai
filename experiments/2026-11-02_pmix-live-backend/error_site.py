"""認証値・URL・例外本文を含めず、障害箇所だけを記録する。"""
from pathlib import Path
import traceback
def error_site(exc):
 return [{'file':Path(f.filename).name,'function':f.name,'line':f.lineno}
         for f in traceback.extract_tb(exc.__traceback__)[-4:]]
