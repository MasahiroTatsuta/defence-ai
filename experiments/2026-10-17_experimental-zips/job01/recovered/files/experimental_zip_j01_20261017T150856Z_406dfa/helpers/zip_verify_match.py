import sys
from pathlib import Path
from pool_data import read,save
from check_output import verify_match
if __name__=='__main__':
    assert sys.version_info[:2]==(3,10)
    dest,spec,job=map(Path,sys.argv[1:])
    save(dest/'check.json',verify_match(dest,read(dest/'card.json'),read(spec),read(job)))
