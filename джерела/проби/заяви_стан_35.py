"""3.5: один стан вибору, явний адресат; без моделі."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import statements as С, внутрішня_мова as В, екран_палітри as П, мовний_шар as М
стил = dict(вибір=dict(схема='тональна', гама='насичені',
                       вибір_кольору={'база': 'moderate_violet', 'база_hex': '#856da1'},
                       обрала=dict(base='stylist', scheme='stylist', saturation='stylist')))
до = П.опис_стану(dict(її={}))['повідомлення']
після = П.опис_стану(dict(її={}, стилістка=стил))['повідомлення']
assert {з['choice'] for з in до['пал-стан']['statements']} == {'pending'}
assert {з['choice'] for з in після['пал-стан']['statements']} == {'stylist'}
assert all(not з.get('rank') for з in після['пал-стан']['statements'])
її = П.опис_стану(dict(її={'схема': 'аналогова'}, стилістка=стил))['повідомлення']
схема, = (з for з in її['пал-стан']['statements'] if з['part'] == 'scheme')
assert схема['values']['value'] == 'analogous'
assert схема['choice'] == 'her'
assert С.автор('рука') == С.автор('she_chose') == С.автор(True) == 'her'
assert С.автор('вона обрала сама') == 'her'
репліка = {'not_recorded': ['occasion_part', 'place']}
промпт = М.промпт_репліки(М.факти_репліки(репліка, {}))
assert 'occasion_part' not in промпт and 'place' in промпт
assert репліка['not_recorded'] == ['occasion_part', 'place']
assert В.заява('areas_not_measured', count=3)['recipient'] == В.заява('areas_not_measured')['recipient'] == 'journal'
print('поточний стан: pending → stylist → her; схема читається за іменем')
print('адресат незалежний від values')
print('перелік авторів один:', ','.join(sorted(С.АВТОРИ)))
