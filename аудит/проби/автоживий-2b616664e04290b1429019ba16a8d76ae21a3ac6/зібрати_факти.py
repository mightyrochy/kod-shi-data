"""Зводить факти з незмінених записів сцен; не ставить оцінок людини."""
import json
import os
from pathlib import Path

OUT = Path(__file__).resolve().parent


def тека_сцени(scene):
    original = OUT / scene
    if (original / 'результат.json').exists():
        return original
    summary = OUT / 'НОВА_БАЗА.md'
    if summary.exists():
        for line in summary.read_text(encoding='utf-8').splitlines():
            if line.startswith('НОВА БАЗА: '):
                destination = line.removeprefix('НОВА БАЗА: ').split(' замінює ', 1)[0]
                target = OUT.parents[2] / destination
                if target.name == scene:
                    return target
    return original


def відносний(path):
    return Path(os.path.relpath(path, OUT)).as_posix()


def прочитати(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def texts(content):
    if isinstance(content, str):
        return content
    return '\n'.join(block.get('text', '') for block in content if block.get('type') == 'text')


def факти(scene):
    folder = тека_сцени(scene)
    result = прочитати(folder / 'результат.json')
    log = (folder / 'лог.txt').read_text(encoding='utf-8')
    evidence_path = folder / 'знімки/доказ.json'
    evidence = прочитати(evidence_path) if evidence_path.exists() else {
        'подія': 'немає доказу завершення стенда', 'вердикт': {'доведено': False}}
    calls = []
    for path in sorted((folder / 'VIDPOVIDI/обмін').glob('*.json')):
        item = прочитати(path)
        request, response = item['запит'], item['відповідь']
        body = json.loads(response['body'])
        text = texts(body.get('content', []))
        call = {'файл': відносний(path), 'модель_запиту': request.get('model'),
                'модель': response.get('headers', {}).get('x-model'),
                'http': response.get('status'), 'finish': body.get('stop_reason'),
                'usage': body.get('usage'), 'початок_відповіді': text[:160]}
        try:
            decoded = json.loads(text)
            call['чистий_json'] = True
            if isinstance(decoded, dict) and isinstance(decoded.get('outfits'), list):
                call['повернуто_образів'] = len(decoded['outfits'])
        except (ValueError, TypeError):
            call['чистий_json'] = False
        for message in request.get('messages', []):
            if message.get('role') != 'user':
                continue
            try:
                payload = json.loads(texts(message.get('content', [])))
            except (ValueError, TypeError):
                continue
            if isinstance(payload, dict) and payload.get('retry'):
                call['причина_повтору'] = payload['retry']
            if isinstance(payload, dict) and 'outfits_wanted' in payload:
                call['запрошено_образів'] = payload['outfits_wanted']
        calls.append(call)
    output_path = folder / 'знімки/вихід_збору_seed3.json'
    output = прочитати(output_path) if output_path.exists() else None
    return {'сцена': scene, 'шлях_сцени': відносний(folder),
            'rc': result.get('rc'), 'секунд': result.get('секунд'),
            'подія': evidence.get('подія') or 'обрив стенда без події завершення',
            'доведено': evidence.get('вердикт', {}).get('доведено'),
            'чому_не_доведено': evidence.get('вердикт', {}).get('чому', []),
            'вихід_збору': output,
            'час_карток_з_логу': [line.strip() for line in log.splitlines()
                                if 'картка за ' in line or line.startswith('2. збирання')],
            'червоні_звірки': [{'рядок': number, 'текст': line.strip()}
                              for number, line in enumerate(log.splitlines(), 1) if line.lstrip().startswith('✗')],
            'знімки_образів': [відносний(p) for p in (folder / 'знімки').glob('ekran_obrazy_povnyi_*.png')],
            'обміни': calls}


if __name__ == '__main__':
    plan = прочитати(OUT / 'ПЛАН.json')
    all_facts = [факти(scene) for scene in plan['scenes'] if (тека_сцени(scene) / 'результат.json').exists()]
    (OUT / 'факти.json').write_text(json.dumps(all_facts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for item in all_facts:
        print(f"{item['сцена']}: rc={item['rc']}, {item['секунд']} с, {len(item['обміни'])} обмінів; {item['подія']}")
