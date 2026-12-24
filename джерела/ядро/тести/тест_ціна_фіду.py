"""Ціна речі — в гривнях, навіть коли жнива записали число іншої валюти (дошка 17928)."""
import tempfile
import unittest
from pathlib import Path
from xml.sax.saxutils import escape

from фід_розбір import читати_yml


def _ціни(*офери):
    тіло = "".join(f'<offer id="ж-{н}" available="true"><name>Плащ</name><price>{ціна}</price><currencyId>UAH</currencyId>'
                   f'<description>{escape(опис)}</description></offer>' for н, (ціна, опис) in enumerate(офери))
    with tempfile.TemporaryDirectory() as тека:
        шлях = Path(тека) / "фід.xml"
        шлях.write_text(f"<yml_catalog><shop><categories/><offers>{тіло}</offers></shop></yml_catalog>", encoding="utf-8")
        return [(о["ціна"], о["ціна_сира"]) for о in читати_yml(str(шлях))[0]]


class ЦінаФіду(unittest.TestCase):
    def test_гривню_називає_картка_а_не_число_без_валюти(self):
        """ж-11224@theoriginals.com.ua: пальто за 4500 грн стояло за 101."""
        опис = "Укорочений плащ із яскравою підкладкою - купити за {} грн на ресейл платформі The Originals"
        self.assertEqual(_ціни(("101", опис.format("4500")), ("4709", опис.format("210 000"))),
                         [(4500.0, "101"), (210000.0, "4709")])

    def test_знижку_й_мовчання_картки_не_чіпає(self):
        опис = "Плащ - купити за {} грн на ресейл платформі"
        self.assertEqual([ц for ц, _ in _ціни(("2250", опис.format("4500")), ("450", опис.format("4499")), ("4500", опис.format("4500")),
                                              ("101", "Плащ"), ("0", опис.format("4500")), ("101", "доставка за 4500 грн"))],
                         [2250, 450, 4500, 101, 0, 101])


if __name__ == "__main__":
    unittest.main()
