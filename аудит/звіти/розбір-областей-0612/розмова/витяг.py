"""Витяг ходів розмови з усіх 8 сцен прогону 06.12: запит (її репліки, записане досі, повтор) і відповідь моделі."""
import json, sys, glob, os
from pathlib import Path
КОРІНЬ = Path('/home/user/kod-shi-data/аудит/проби/Прогін-пачки-0612')

def текст_запиту(д):
    м = д['запит']['messages']
    return ''.join(c.get('text', '') for x in м for c in (x['content'] if isinstance(x['content'], list) else [{'text': x['content']}]))

def текст_відповіді(д):
    тіло = д['відповідь'].get('body')
    try:
        б = json.loads(тіло)
    except Exception:
        return тіло
    if isinstance(б, dict) and 'content' in б:
        return ''.join(c.get('text', '') for c in б['content'] if isinstance(c, dict))
    if isinstance(б, dict) and 'choices' in б:
        return б['choices'][0]['message']['content']
    return тіло

def обʼєкт(т):
    і = т.find('{')
    if і < 0: return None
    try:
        return json.JSONDecoder().raw_decode(т, і)[0]
    except Exception:
        return None

def вид(т):
    if 'talking with a woman about the day' in т[:400]: return 'розмова'
    if 'Build outfits for her case' in т[:400]: return 'складання'
    if 'Put together one outfit for her case' in т[:400]: return 'рука34'
    if 'Ти стилістка Люстерка' in т[:600] and '"facts"' in т: return 'картка'
    if 'Choose one of the offered' in т[:400]: return 'вибір'
    if 'Improve the outfits' in т[:400]: return 'ремонт'
    if 'You are Liusterko' in т[:400]: return 'палітра'
    return 'інше'

def сцени():
    return sorted(п.name for п in КОРІНЬ.iterdir() if п.is_dir())

def обміни(сцена):
    for ф in sorted((КОРІНЬ / сцена / 'VIDPOVIDI' / 'обмін').glob('*.json')):
        д = json.load(open(ф))
        т = текст_запиту(д)
        yield ф.name, вид(т), т, текст_відповіді(д)
