"""Перевіряє офлайн завантаження обох історичних форматів проби мотиву."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import проба_мотиву_фото as проба

МОДУЛЬ_ПРОМПТІВ = """
ПРОМПТ_НАБОРУ = {"одяг": "візерунок"}

def набір_слота(слот):
    return "одяг"

def _підставити(шаблон, тип):
    return f"{шаблон}: {тип}"

def _запит(модель, текст, картинки, **параметри):
    return {"запит": текст, "фото": картинки[0]}
"""

МОДУЛЬ_РОЗБОРУ = """
МІТКА = "зі старого розбору"

def нормалізувати(відповідь, набір):
    return {**відповідь, "мітка": МІТКА}
"""


def git(корінь, *аргументи):
    """Виконує Git у тимчасовому репозиторії тесту."""
    return subprocess.run(
        ["git", "-C", str(корінь), "-c", "user.name=Тест", "-c", "user.email=test@example.invalid",
         "-c", "commit.gpgsign=false", *аргументи],
        check=True, capture_output=True, text=True,
    ).stdout.strip()


class ПеревіркаІсторичноїПроби(unittest.TestCase):
    """Старі й нові ревізії дають промпт та розбір із відповідного коміту."""

    def test_моноліт_і_модулі(self):
        with tempfile.TemporaryDirectory() as тека:
            корінь = Path(тека)
            джерела = корінь / "джерела"
            джерела.mkdir()
            git(корінь, "init", "-b", "main")
            фасад = джерела / "жнива_v2.py"
            фасад.write_text(МОДУЛЬ_ПРОМПТІВ + МОДУЛЬ_РОЗБОРУ, encoding="utf-8")
            git(корінь, "add", ".")
            git(корінь, "commit", "-m", "Моноліт")
            моноліт = git(корінь, "rev-parse", "HEAD")

            фасад.unlink()
            (джерела / "жнива_промпти.py").write_text(
                "import жнива_розбір as _РОЗБІР\n" + МОДУЛЬ_ПРОМПТІВ.replace(
                    'return f"{шаблон}: {тип}"', 'return f"{шаблон}: {тип}, {_РОЗБІР.МІТКА}"'
                ),
                encoding="utf-8",
            )
            (джерела / "жнива_розбір.py").write_text(МОДУЛЬ_РОЗБОРУ, encoding="utf-8")
            git(корінь, "add", "-A")
            git(корінь, "commit", "-m", "Модулі без фасаду")
            поділ = git(корінь, "rev-parse", "HEAD")

            with patch.object(проба, "ТУТ", джерела):
                for реф, запит in ((моноліт, "візерунок: сорочка"),
                                    (поділ, "візерунок: сорочка, зі старого розбору")):
                    with self.subTest(реф=реф):
                        промпти, розібрати = проба.старий_v2(реф)
                        вихід = проба.v2(промпти, розібрати, "фото", "сорочка", "верх")
                        self.assertEqual(вихід, {"запит": запит, "фото": "фото", "мітка": "зі старого розбору"})


if __name__ == "__main__":
    unittest.main()
