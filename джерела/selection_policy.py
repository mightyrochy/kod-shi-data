"""Спільні обмеження, цілі та походження кандидатів відбору."""
from реєстр_правил import ТИПОВИЙ_НАМІР
import реєстр_намір as _РН
import json as _json
import random as _random
import паспорт_поля as _ПП


def ідентичність(значення, _кеш=None):
    """Стійкий ключ речі, образу або службової групи без позиції у списку.

    `_кеш` — ключі словників без ід за `id()` на час одного сорту (`порядок`): кандидат слота — кортеж (відстань, річ,
    вікно), і те саме вікно запиту серіалізувалось для кожної речі (наряд Збирання-запити-час, 13.11)."""
    if isinstance(значення, dict):
        for поле in ('id', 'ід', 'н'):
            if значення.get(поле) is not None:
                return str(значення[поле])
        if _кеш is not None:
            к = _кеш.get(id(значення))
            if к is None:
                к = _кеш[id(значення)] = _json.dumps(значення, sort_keys=True, ensure_ascii=False, default=str)
            return к
    if isinstance(значення, (tuple, list)):
        return _json.dumps([ідентичність(v, _кеш) for v in значення], ensure_ascii=False)
    return _json.dumps(значення, sort_keys=True, ensure_ascii=False, default=str)


def порядок(значення, сід=0, мітка=''):
    """Впорядкувати за ід, тоді перемішати сталим сідом у межах заданого ярусу."""
    # словники живі весь сорт (їх тримає `значення`), тож `id()` не повторюється
    кеш = {}
    вих = sorted(значення, key=lambda v: ідентичність(v, кеш))
    if сід:
        _random.Random('%d|%s' % (сід, мітка)).shuffle(вих)
    return вих


def опис(намір=ТИПОВИЙ_НАМІР, мета_важливо=None):
    """Описати незалежні обмеження й цілі через чинний реєстр намірів."""
    н = _РН.канон_намір(намір)
    return dict(constraints=dict(gates="required", veto="required", doses="independent"),
                goals=dict(intent=н, intent_source=_ПП.походження(_ПП.ВИВЕДЕНЕ),
                           intent_rules=_РН.намір(н, мета_важливо),
                           edge="inside_palette", pole="preserve", band="occasion"),
                order="identity")


def намір(код, мета_важливо=None):
    """Прочитати судові цілі з того самого опису, що бачить стилістка."""
    return опис(код, мета_важливо)["goals"]["intent_rules"]


def на_дріт(політика):
    """Залишити коди й числа політики, без внутрішніх підписів реєстру."""
    ц = політика["goals"]
    н = ц["intent_rules"]
    return dict(політика, goals=dict({к: v for к, v in ц.items() if к != "intent_rules"},
                                    count_limits=н["рахункові"],
                                    bold_branches=н["сміливі_гілки"]))


def з_дозою(річ, гілка, ціль):
    """Додати незалежну дозу, зберігши вже призначені іншим осям цілі."""
    д = dict(річ.get("_дози") or {})
    д[гілка] = int(ціль)
    return dict(річ, _дози=д)


def дози(річ):
    """Прочитати незалежні дози або старий запис однієї дози."""
    if not isinstance(річ, dict):
        return {}
    if "_дози" in річ:
        return річ["_дози"]
    return ({річ.get("гілка") or "ядро":
             int(річ["_доза"])} if "_доза" in річ else {})


def без_доз(річ):
    """Прибрати лише службові обмеження для внутрішнього стратифікованого добору."""
    return {к: v for к, v in річ.items() if к not in ("_дози", "_доза")}

