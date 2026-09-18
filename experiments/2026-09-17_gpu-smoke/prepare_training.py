import sys
from pathlib import Path
import yaml
from smoke_config import make_config

sample = Path.cwd()
out = Path(sys.argv[1]).resolve()
base = yaml.safe_load((sample/'R8_contest_open_sample_S_phase2.yaml').read_text())
config = make_config(base,out/'training')
(out/'smoke_config.yaml').write_text(yaml.safe_dump(config,sort_keys=False))
print('Prepared',out/'smoke_config.yaml')
