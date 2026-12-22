# Опис речі без зйомки

Рішення менеджера (#6058, 7700848376): опис речі каже лише про річ. Речення про зйомку не дають стилістці відомостей про
річ, а займають місце в запиті складання. Через них рукавичкам (#6195) не вистачало підлоги 20 речей на вид.

## Що зроблено

1. **Крок запису.** Запит опису з фото (`річ_з_фото.промпт_фото`, поле `description`) просить писати лише про річ:
   без тла, манекена, моделі, пози, світла, того, що показує який кадр, і без чужих речей та підпису. Те саме діє для її
   речей з фото.
2. **Наявні описи, один раз.**
   - `кандидати.py`: 66 585 речень з 25 818 описів мають слова про зйомку. Це лише відбір для моделі, а не рішення.
   - Перше читання малою моделлю за підпискою (`запит.txt`): 19 505 речень лише про зйомку.
   - Друге, окреме читання тих 19 505 (`запит-перевірка.txt`): 1 537 з них кажуть щось про саму річ, наприклад
     пояс із тієї ж тканини, частину комплекту чи те, як річ носять. Ці речення лишаються.
   - Запобіжник (`речення.явно_зйомка`): прибрати можна лише речення з явною ознакою зйомки чи чужої речі («not part
     of», «background», «caption», «worn with» тощо). Він повернув ще 1 149 речень, які обидва читання пропустили, — серед
     них «In the photos, the kimono is cinched at the waist with a matching light blue wide fabric belt …» і «The second
     photo shows only the belt, which is a slim black leather strap …» (річ — сам пояс).
   - `звести.py` → `прибрані.json.gz`: прибрано 16 819 речень.
   - `почистити.py`: опис втрачає лише цілі речення, решта лишається слово в слово, абзаци — абзацами. Змінено
     13 362 описи. Їхній текст скоротився з 16,65 млн до 14,63 млн знаків (−12 %); на весь каталог це −6,5 %.
3. **Повернення.** Первісні описи змінених записів лежать у `первісні_описи.jsonl.gz` ([ід, опис]). Щоб повернути,
   їх записують назад у поле «опис».

## Що прибрано (вибірка)

- «The model wears it with dark, slim-fitting trousers, but those are not part of this item.»
- «The photo shows a single shoe in profile against a plain light grey background, facing left …»
- «The caption names only this dress, so the grey turtleneck top, black tights, and black lace-up ankle boots worn with it are not part of the item.»

Що повернули друге читання й запобіжник (вибірка):
- «In the photos, the kimono is cinched at the waist with a matching light blue wide fabric belt …»
- «In the first image the coat is buttoned at the front and the wearer's hands rest at her sides near the pockets.»
- «The first image shows a white long-sleeved bodysuit in a smooth, lightly sheened, stretchy fabric …»

## Перевірено

`тест_інваріанти.Ядро_ЗапитСкладанняОбсяг.test_стилістка_бачить_не_менше_20_речей_кожного_виду` на сцені
ж3_театр_тріада в мороз проходить з рукавичками в пулі. Тест `ОписЛишеПроРіч`.
