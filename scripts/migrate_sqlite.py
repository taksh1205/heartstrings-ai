"""Offline migration into an empty, already initialized PostgreSQL database."""
import argparse, json, os, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from migration import inspect_source, copy_rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',type=Path,required=True,help='Existing data directory, including original uploads')
    p.add_argument('--apply',action='store_true',help='Actually write to the empty PostgreSQL target; default is dry run')
    args=p.parse_args()
    rows,manifest=inspect_source(args.data/'heartstrings.db',args.data)
    report={'mode':'apply' if args.apply else 'dry-run','table_counts':{t:len(v) for t,v in rows.items()},'verified_original_media':len(manifest),'sessions_and_invites':'not migrated; sign in again and reissue invitations'}
    if args.apply:
        import psycopg
        with psycopg.connect(os.environ['HEARTSTRINGS_DATABASE_URL'],connect_timeout=10) as conn:
            conn.execute("SET LOCAL lock_timeout = '15s'")
            copy_rows(conn,rows)
            # Verify original uploads again before committing.
            after,after_manifest=inspect_source(args.data/'heartstrings.db',args.data)
            if after != rows or after_manifest != manifest:
                raise ValueError('Source changed during migration; stop all writers and retry')
    print(json.dumps(report,indent=2))

if __name__=='__main__': main()
