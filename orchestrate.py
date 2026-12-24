"""Run commands from the project directory with one stable Compose project."""
import secrets, os, sys, subprocess
from pathlib import Path

if __name__=='__main__':
    os.chdir(Path(__file__).resolve().parent)
    env=Path('.airflow.env')
    if not env.exists():
        with env.open('x') as out:
            for name in ['AF_DB_PASSWORD','AF_SECRET','AF_ADMIN_PASSWORD']:
                print(name+'='+secrets.token_hex(24),file=out)
        env.chmod(0o600)
    for line in env.read_text().splitlines():
        key,value=line.split('=',1)
        os.environ[key]=value
    args=sys.argv[1:] or ['up','--build','-d']
    sys.exit(subprocess.call(['docker','compose','-f','compose.yaml','-f','compose.airflow.yaml',*args]))
