"""Bounded, authenticated GET smoke on synthetic data, never production.

Run with the interpreter in runtime.txt. The audit bootstrap disables dotenv,
provider configuration and outbound connections before any application import.
"""
from pathlib import Path
import argparse
import ast
import json
import platform
import runpy

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]


def collect_checks():
    from backend.app import create_app
    from backend.extensions import db
    from backend.models.event import Event
    from tests.conftest import _seed_member_with_event, auth_id

    app = create_app('testing')
    assert app.config['TESTING']
    assert app.config['SQLALCHEMY_DATABASE_URI'] == 'sqlite:///:memory:'
    assert 'billbro.index' in app.view_functions, 'Fallback app is not a valid audit target'
    required_runtime = (ROOT / 'runtime.txt').read_text().strip().removeprefix('python-')
    result = {
        'runtime': platform.python_version(), 'required_runtime': required_runtime,
        'registered_routes': [], 'template_references': [], 'get_smoke': [],
    }
    for rule in app.url_map.iter_rules():
        result['registered_routes'].append({
            'endpoint': rule.endpoint, 'rule': str(rule), 'methods': sorted(rule.methods),
        })
    for file in sorted((ROOT / 'backend').rglob('*.py')):
        tree = ast.parse(file.read_text(encoding='utf-8-sig'))
        for call in ast.walk(tree):
            if (isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                    and call.func.id == 'render_template' and call.args
                    and isinstance(call.args[0], ast.Constant)
                    and isinstance(call.args[0].value, str)):
                name = call.args[0].value
                result['template_references'].append({
                    'path': file.relative_to(ROOT).as_posix(), 'line': call.lineno,
                    'template': name, 'exists': (ROOT / 'templates' / name).is_file(),
                })
    with app.app_context():
        try:
            db.create_all()
            uid = _seed_member_with_event()
            eid = Event.query.first().id
            client = app.test_client()
            with client.session_transaction() as session:
                session['_user_id'] = auth_id(client, uid)
                session['_fresh'] = True
            cases = [(url, 200, None) for url in [
                '/?show=1', '/ueber-uns', '/restaurants', '/dashboard/', '/events/',
                '/events/?tab=archiv', '/events/?tab=statistik', f'/events/{eid}',
                f'/events/{eid}?tab=billbro', '/ggl/', '/member/', '/member/profile',
                '/member/security', '/health', '/health/db',
            ]]
            cases += [
                ('/', 302, '/dashboard/'),
                (f'/billbro/?event_id={eid}', 302, f'/events/{eid}?tab=billbro'),
                (f'/billbro/{eid}/calculator', 302, f'/events/{eid}?tab=billbro'),
                ('/accounting/', 403, None),
            ]
            for url, status, location in cases:
                check = {'url': url, 'expected_status': status, 'expected_location': location}
                try:
                    response = client.get(url, follow_redirects=False)
                    check.update(status=response.status_code,
                                 location=response.headers.get('Location'),
                                 html_bytes=len(response.data))
                    check['passed'] = (response.status_code == status
                                       and (location is None or check['location'] == location))
                except Exception as exc:
                    check.update(error_type=type(exc).__name__, passed=False)
                result['get_smoke'].append(check)
        finally:
            db.session.remove()
            db.drop_all()
    # Static template references are an inventory, including inactive legacy code.
    # Each GET above is an executed contract; a login redirect cannot count as success.
    result['passed'] = (result['runtime'] == required_runtime
                        and all(check['passed'] for check in result['get_smoke']))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUT / 'RUNTIME_CHECKS.json')
    args = parser.parse_args()
    runpy.run_path(str(OUT / 'run_existing_tests.py'), run_name='audit_setup')
    result = collect_checks()
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({key: result[key] for key in
                     ('runtime', 'required_runtime', 'passed', 'get_smoke')}, indent=2))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
