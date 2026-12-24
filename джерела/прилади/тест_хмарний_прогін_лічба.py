import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

КОРІНЬ = Path(__file__).resolve().parents[2]
шлях = КОРІНЬ / "аудит/проби/драйвер_хмарного_прогону.py"
спец = importlib.util.spec_from_file_location("драйвер", шлях)
драйвер = importlib.util.module_from_spec(спец)
спец.loader.exec_module(драйвер)


class Лічба(unittest.TestCase):
    def test_записані_виклики(self):
        with tempfile.TemporaryDirectory() as tmp:
            тека = Path(tmp)
            відповіді = тека / "VIDPOVIDI"
            відповіді.mkdir()
            for номер in range(4):
                (відповіді / f"seed3_{номер}_модель.txt").write_text("── ВІДПОВІДЬ (1) ──", encoding="utf-8")
            (тека / "done.txt").write_text('{}', encoding="utf-8")
            (тека / "результат.json").write_text('{}', encoding="utf-8")
            результат = драйвер.лічба_жива(тека)
            self.assertEqual(результат["викликів"], 4)
            for поле in ("usd", "вихід", "не200"):
                self.assertIsNone(результат[поле])
            self.assertIn("не лічено:", результат["причина"])

    def test_лише_відповіді(self):
        with tempfile.TemporaryDirectory() as tmp:
            тека = Path(tmp); відповіді = тека / "VIDPOVIDI"; відповіді.mkdir()
            (відповіді / "seed3_01_модель.txt").write_text("── ВІДПОВІДЬ (1) ──", encoding="utf-8")
            (відповіді / "seed3_02_ПРИМІРЯННЯ.txt").write_text("── КАДР: 1 ──", encoding="utf-8")
            (відповіді / "інше.txt").write_text("── ВІДПОВІДЬ (1) ──", encoding="utf-8")
            self.assertEqual(драйвер.лічба_жива(тека)["викликів"], 1)

    def test_сервер(self):
        with tempfile.TemporaryDirectory() as tmp:
            журнал = Path(tmp) / "журнал.jsonl"
            журнал.write_text(json.dumps({"початок_utc": "00:00:01", "usd": 0.1, "вихід": 10, "статус": 200}) + "\n", encoding="utf-8")
            self.assertEqual(драйвер.лічба_сервера(журнал, 0, 2), {"викликів": 1, "usd": 0.1, "вихід": 10, "не200": 0})


class ЗаписПрогону(unittest.TestCase):
    def test_поломка_чинна_остання_а_слід_каже_чому_складено_вдруге(self):
        """Прогін 22.12: підсумок показував першу поломку, яку ядро вже замінило, і причини третього складання не було."""
        заяви = [{"заява": "hand_2_breakage", "рука": 2, "правила": ["K-PAL-18"], "місця": ["judge"], "пул": {}},
                 {"заява": "hand_2_breakage_judge", "рука": 2, "правила": ["K-PAL-18"], "суд": []},
                 {"заява": "hand_2_breakage_retry", "рука": 2, "було": ["K-PAL-18"], "стало": ["K-KOH-02"]},
                 {"заява": "hand_2_breakage", "рука": 2, "правила": ["K-KOH-02"], "місця": ["pool"], "пул": {"низ": 1}}]
        with tempfile.TemporaryDirectory() as тимчасова:
            (Path(тимчасова) / "вихід_збору_seed3.json").write_text(json.dumps({"вироки_ядра": заяви}), encoding="utf-8")
            поломка = драйвер.поломка_руки_2(тимчасова)
        self.assertEqual(поломка["правила"], ["K-KOH-02"])
        self.assertEqual([(з["заява"], з.get("пул"), з.get("суд")) for з in поломка["слід"]],
                         [("hand_2_breakage", False, None), ("hand_2_breakage_judge", None, False),
                          ("hand_2_breakage_retry", None, None), ("hand_2_breakage", True, None)])

    def test_результат_пише_фактичну_модель(self):
        for жива in (True, False):
            with self.subTest(жива=жива), tempfile.TemporaryDirectory() as тимчасова:
                тека = Path(тимчасова)
                сцени = тека / "сцени.json"
                сцени.write_text(json.dumps([["сцена", "повне", "1"]]), encoding="utf-8")
                змінні = {"FOTO": "0", "MODEL": "qwen/qwen3.5-9b", "MODEL_MOVA": "mamaylm"}
                команда = [str(шлях), str(тека), str(сцени), "0", "1", "sha"]
                очікувана = "sonnet" if жива else "claude-sonnet-5-6"
                оточення = {"DO": "kartky", "MODEL": "успадкована", "MODEL_MOVA": "успадкована"}
                if жива:
                    оточення["ZHYVA"] = очікувана
                else:
                    команда.extend(["--сервер", str(тека / "сервер.py")])
                with (
                    patch.object(sys, "argv", команда),
                    patch.dict(os.environ, оточення, clear=True),
                    patch.object(драйвер.subprocess, "check_output", return_value=json.dumps(змінні)),
                    patch.object(драйвер.subprocess, "run") as запуск,
                    patch.object(драйвер.subprocess, "Popen") as сервер,
                    patch.object(драйвер.time, "sleep"),
                ):
                    запуск.return_value.returncode = 0
                    def стенд(*_, env, **__):
                        (Path(env["ZNIMKY"]) / "доказ.json").write_text(
                            json.dumps({"модель": {"версії": ["claude-sonnet-5-6"]}}), encoding="utf-8")
                        return запуск.return_value
                    запуск.side_effect = стенд
                    драйвер.main()

                результат = json.loads((тека / "сцена__1/результат.json").read_text(encoding="utf-8"))
                self.assertEqual(результат["змінні"]["MODEL"], очікувана)
                self.assertEqual(результат["версії_моделі"], ["claude-sonnet-5-6"])
                if жива:  # ZHYVA=sonnet версії не називає: підпис сцени бере її із запису стенда
                    self.assertIn("claude-sonnet-5-6 (ZHYVA)", (тека / "сцена__1/код.txt").read_text(encoding="utf-8"))
                self.assertEqual(результат["змінні"],
                                 {"MODEL": очікувана, "MODEL_MOVA": очікувана, "DO": "kartky", "FOTO": "0"})

                env = запуск.call_args.kwargs["env"]
                if жива:
                    сервер.assert_not_called()
                    self.assertEqual(env["ZHYVA"], очікувана)
                    self.assertNotIn("MODEL", env)
                    self.assertNotIn("MODEL_MOVA", env)
                else:
                    сервер.assert_called_once()
                    self.assertEqual(env["MODEL"], очікувана)
                    self.assertEqual(env["MODEL_MOVA"], очікувана)



if __name__ == "__main__":
    unittest.main()
