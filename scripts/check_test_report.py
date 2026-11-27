"""Fail release CI if required tests are absent, skipped, or unsuccessful."""
import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

REQUIRED_POSTGRES = {'test_real_postgres_migration','test_real_pgvector_cache_scoping'}

def validate(path, postgres=False):
    cases=list(ET.parse(path).iter('testcase'))
    if not cases:
        raise ValueError('No test cases recorded')
    failed=[c.get('name') for c in cases if c.find('failure') is not None or c.find('error') is not None]
    if failed:
        raise ValueError(f'Failed tests: {failed}')
    if postgres:
        passed={c.get('name') for c in cases if c.find('skipped') is None}
        missing=REQUIRED_POSTGRES-passed
        if missing:
            raise ValueError(f'Required PostgreSQL tests missing or skipped: {sorted(missing)}')
    print(f'Validated {len(cases)} recorded cases; PostgreSQL required={postgres}')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report',type=Path)
    parser.add_argument('--require-postgres',action='store_true')
    args=parser.parse_args()
    validate(args.report,args.require_postgres)
