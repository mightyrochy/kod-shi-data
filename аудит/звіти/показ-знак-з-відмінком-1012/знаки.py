"""Знаки назви в реченнях відповідей тексту картки прогону: скільки з відмінком, скільки без, і де стоять ті, що без.

Запуск: python3 знаки.py <git-посилання> <тека прогону>, напр.
python3 знаки.py origin/claude/прогін-пачки-1012-2 аудит/проби/Прогін-пачки-1012-2/
"""
import re
import subprocess
import sys

посилання, тека = sys.argv[1], sys.argv[2]
вивід = subprocess.run(["git", "-c", "core.quotepath=false", "grep", "-h", "-o", "-E", r'"says":"[^"]*"', посилання,
                        "--", f"{тека.rstrip('/')}/*/VIDPOVIDI/*.txt"], capture_output=True, text=True, check=False).stdout
речення = вивід.splitlines()
голі = [м for р in речення for м in re.findall(r'[^."]{0,50}\{f\d+\}[^."]{0,30}', р)]
print(f"рядків says у файлах VIDPOVIDI (запит повтору несе й речення першої спроби): {len(речення)}; знаків без відмінка: {len(re.findall(r'\{f\d+\}', вивід))}; "
      f"з відмінком: {len(re.findall(r'\{f\d+:[нрдзом]\}', вивід))}")
for г in голі:
    print("·", г.strip())
