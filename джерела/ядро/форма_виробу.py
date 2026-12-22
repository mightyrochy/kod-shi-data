"""K-MAT-02. Окремо тримкість готової речі й характер складок (тема 4, VII.1, тема 13)."""
from dataclasses import dataclass

from slots import ВЕЛИКІ_ПОВЕРХНІ
from .назва_з_запису import ФОРМА_ТКАНИНИ
from .правила_речі.основа import код


@dataclass(frozen=True)
class Форма:
    контур: str
    тримкість: str
    складки: str

    @property
    def поведінка(self):
        """Лише узгоджені описи свідчать про певну поведінку. Форма подолу сама її не визначає. Форму тримає і
        жорстка, і напівжорстка річ («keeps its overall shape») з чіткими краями: K-MAT-02 каже «structured fabrics»."""
        if self.тримкість == "soft" and self.складки == "fluid":
            return "flow"
        if self.тримкість in ("semi_rigid", "rigid") and self.складки == "crisp":
            return "hold_shape"
        return None


def з_виробу(річ):
    """Поведінка одного готового виробу. Загальна вимога до комплекту не називає конкретної частини."""
    if річ.слот not in ВЕЛИКІ_ПОВЕРХНІ or річ.слот == "комплект":
        return None
    значення = []
    for поле in ("silhouette", *ФОРМА_ТКАНИНИ):
        відоме = код(річ, поле)
        if not відоме or річ.код[поле].джерело not in ("фото", "крамниця"):
            return None
        значення.append(відоме)
    return Форма(*значення)


def задум_заміни(носіння, стара, нова):
    """За явної примірки того ж місця переносимо лише вимогу до лінії. Як сидітиме заміна, ще невідомо."""
    if стара is None or нова is None or стара.слот != нова.слот:
        return {}
    задум = носіння.get("material_role")
    return {"material_role": задум} if задум is not None else {}
