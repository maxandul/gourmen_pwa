"""Synthetic PostgreSQL checks in a disposable cluster; accepts no database URL."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def clean_environment():
    return {'PATH': os.environ.get('PATH','/usr/bin:/bin'), 'LANG':'C.UTF-8',
            'PYTHON_DOTENV_DISABLED':'1', 'PYTEST_DISABLE_PLUGIN_AUTOLOAD':'1','FLASK_ENV':'testing'}


class PrivateCluster:
    def __init__(self,pg_bin,pg_share=None,*,standalone=False):
        self.pg_bin=Path(pg_bin).resolve()
        self.pg_share=Path(pg_share).resolve() if pg_share else (
            self.pg_bin.parents[3]/'share/postgresql'/self.pg_bin.parent.name
            if len(self.pg_bin.parents)>3 else self.pg_bin/'missing-share')
        self.standalone=standalone;self.temp=None;self.started=False;self.env=clean_environment()

    def command(self,name,*args):
        return subprocess.run([str(self.pg_bin/name),*map(str,args)],env=self.env,
                              check=True,capture_output=True,text=True,timeout=30)

    def __enter__(self):
        for name in ('initdb','postgres','pg_ctl'):
            if not (self.pg_bin/name).is_file():raise RuntimeError(f'PostgreSQL executable missing: {name}')
        if not (self.pg_share/'postgres.bki').is_file():raise RuntimeError('PostgreSQL share directory missing; use --pg-share')
        self.temp=tempfile.TemporaryDirectory(prefix='gourmen-private-pg-',dir='/tmp')
        self.root=Path(self.temp.name);self.data=self.root/'data';self.socket_dir=self.root/'socket'
        self.socket_dir.mkdir(mode=0o700)
        try:
            self.command('initdb','-D',self.data,'-L',self.pg_share,'--no-locale','-E','UTF8',
                         '-U','audit_owner','--auth-local=trust','--auth-host=reject')
            with (self.data/'postgresql.conf').open('a') as f:
                f.write(f"\nlisten_addresses = ''\nunix_socket_directories = '{self.socket_dir}'\nmax_connections = 20\n")
            if not self.standalone:
                self.command('pg_ctl','-D',self.data,'-l',self.root/'server.log','-w','-t','15','start')
                self.started=True
            print(self.command('postgres','--version').stdout.strip(),flush=True)
            return self
        except BaseException:
            self.close();raise

    def single_sql(self,database,statement):
        if not self.temp or not self.standalone:raise RuntimeError('Requires own initialized private cluster')
        return subprocess.run([str(self.pg_bin/'postgres'),'--single','-j','-D',str(self.data),
            '-c','exit_on_error=on','-c','log_error_verbosity=verbose',database],
            input=statement.rstrip()+('' if statement.rstrip().endswith(';') else ';')+'\n\n',env=self.env,check=True,capture_output=True,text=True,timeout=30)

    def close(self):
        try:
            if self.temp and (self.data/'postmaster.pid').exists():
                self.command('pg_ctl','-D',self.data,'-m','immediate','-w','-t','15','stop')
        finally:
            if self.temp:self.temp.cleanup();self.temp=None
            self.started=False

    def __exit__(self,*args):self.close()


class ClusterPlugin:
    def __init__(self,cluster,evidence_dir=None):self.cluster=cluster;self.evidence_dir=evidence_dir;self.skipped=0
    def pytest_configure(self,config):
        config._gourmen_pg_evidence_dir=self.evidence_dir
        if self.cluster.standalone:config._gourmen_pg_standalone=self.cluster
        else:config._gourmen_pg_socket=self.cluster.socket_dir
    def pytest_runtest_logreport(self,report):
        if report.skipped:self.skipped+=1
    def pytest_sessionfinish(self,session,exitstatus):
        # Every selected check is required in its mode; a skip is not evidence.
        if self.skipped and session.exitstatus==0:session.exitstatus=1


def test_paths(standalone):
    if standalone:return ['tests/postgresql/test_standalone_schema.py']
    return ['tests/postgresql/test_migration_chain.py',
            'tests/postgresql/test_order_concurrency.py',
            'tests/postgresql/test_credential_concurrency.py',
            'tests/postgresql/test_deploy_lock_concurrency.py']


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pg-bin',required=True,type=Path)
    parser.add_argument('--pg-share',type=Path)
    parser.add_argument('--single-user',action='store_true')
    parser.add_argument('--evidence-dir',type=Path)
    args=parser.parse_args(argv)
    evidence_dir=args.evidence_dir.resolve() if args.evidence_dir else None
    if evidence_dir:evidence_dir.mkdir(parents=True,exist_ok=True)
    os.chdir(ROOT);sys.path.insert(0,str(ROOT))
    for name in list(os.environ):del os.environ[name]
    os.environ.update(clean_environment())
    import dotenv
    dotenv.load_dotenv=lambda *a,**kw:False
    def blocked(*args,**kwargs):raise RuntimeError('Private PostgreSQL runner blocks outbound sockets')
    socket.socket.connect=blocked;socket.create_connection=blocked
    import pytest
    try:
        with PrivateCluster(args.pg_bin,args.pg_share,standalone=args.single_user) as cluster:
            return pytest.main(test_paths(args.single_user)+['-q','--tb=short','--disable-warnings','-p','no:cacheprovider'],
                               plugins=[ClusterPlugin(cluster,evidence_dir)])
    except (RuntimeError,OSError,subprocess.SubprocessError) as exc:
        print('Private PostgreSQL checks could not run: '+type(exc).__name__,file=sys.stderr)
        return 2


if __name__=='__main__':raise SystemExit(main())
