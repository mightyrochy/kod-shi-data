"""Передстартова перевірка та послідовний запуск призначеного плану."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
BUILD = ROOT.parent / 'tmp' / 'build-tree'
CACHE = Path(r'C:\Users\gemini\pyodide')


def api(path='', body=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request('http://127.0.0.1:1234/api/v1/models' + path,
                                    data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=300) as response:
        return {'status': response.status, 'body': json.load(response)}


def перевірити_середовище():
    evidence = {'час': datetime.now(timezone.utc).isoformat(), 'до': api(), 'перевірки': []}
    (OUT / 'середовище.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
    if any(m['loaded_instances'] for m in evidence['до']['body']['models']):
        raise RuntimeError('Перед стартом сервер тримає чужі моделі')
    for model, context in [('qwen/qwen3.5-9b', 57344), ('mamaylm-gemma-3-12b-it-v2.0', 24576)]:
        check = {'модель': model, 'контекст': context}
        evidence['перевірки'].append(check)
        try:
            check['load'] = api('/load', {'model': model, 'context_length': context,
                                         'parallel': 1, 'echo_load_config': True})
            instance = check['load']['body']['instance_id']
            check['стан'] = api()
            actual = next(i for m in check['стан']['body']['models'] if m['key'] == model
                          for i in m['loaded_instances'] if i['id'] == instance)
            assert actual['config']['context_length'] == context and actual['config']['parallel'] == 1, actual
            print(f'Підтверджено {model}: контекст {context}, parallel=1', flush=True)
        finally:
            if check.get('load', {}).get('body', {}).get('instance_id'):
                check['unload'] = api('/unload', {'instance_id': check['load']['body']['instance_id']})
            (OUT / 'середовище.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')


def main():
    os.environ.update(PYTHONUTF8='1', PYTHONIOENCODING='utf-8')
    if '--після-перевірки' not in sys.argv:
        перевірити_середовище()
    if '--лише-середовище' in sys.argv:
        return 0
    cmd = [sys.executable, str(ROOT / 'аудит/проби/записати_план.py'), str(OUT / 'ПЛАН.json'),
           str(BUILD), str(CACHE), str(OUT)]
    started = datetime.now(timezone.utc).isoformat()
    try:
        with (OUT / 'запускач.txt').open('w', encoding='utf-8') as log:
            rc = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, timeout=48600).returncode
    finally:
        # Перша команда після виходу запускача звільняє GPU для наступного наряду.
        mark_rc = subprocess.run([sys.executable, str(ROOT / 'аудит/проби/кінець_моделі.py')], cwd=ROOT).returncode
    (OUT / 'запуск.json').write_text(json.dumps({'команда': cmd, 'початок': started,
        'кінець': datetime.now(timezone.utc).isoformat(), 'rc': rc, 'кінець_моделі_rc': mark_rc},
        ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'План завершено: rc={rc}; позначка кінця моделей: rc={mark_rc}', flush=True)
    return rc


if __name__ == '__main__':
    raise SystemExit(main())
