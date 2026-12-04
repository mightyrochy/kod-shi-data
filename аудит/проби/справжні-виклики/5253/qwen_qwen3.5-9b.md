Прогін 3 — `MODEL_MOVA=qwen/qwen3.5-9b`.

#  qwen/qwen3.5-9b
- модель: `qwen/qwen3.5-9b`; response_format у тілі запиту: так (з голови, `дріт['response_format']`)
- спроба_1: HTTP 200, 52.69 с, вхід 8253 т, вихід 162 т, читач: {"прийнято": false, "поле": "facts.goal_zones", "причина": "quote is not her verbatim words: 'мініус вісім'"}
- спроба_2: HTTP 200, 1.78 с, вхід 8298 т, вихід 118 т, читач: {"прийнято": true, "поле": null, "причина": null}
- повтор: {"field": "facts.goal_zones", "reason": "quote is not her verbatim words: 'мініус вісім'", "instruction": "Your previous answer was rejected: fix the named field and answer again by answer_schema."}

## Сира відповідь (спроба 1)
```
{"reply":"Тобі буде дванадцять градусів морозу на шляху до офісу.","need":"case","facts":{"temperature_c":{"value":2,"quote":"мінус вісім"},"goal_extra":{"value":["comfort"],"quote":"до офісу"},"goal_zones":{"value":["arms"],"quote":"мініус вісім"},"palette":{"value":"neutrals_plus_accent","quote":"офіс"},"intent":{"value":"conventional","quote":"офіс"}},"story":[{"text":"She mentions -8 degrees (2 C band) and walking to the office.","about":"other","quote":"мінус вісім до офісу пішки"}],"tool":{ "name":"save_scenario", "args": { "as_new": true } } }
```

## Сира відповідь (спроба 2, після повтору)
```
{"reply": "Розумію, що сьогодні мінус вісім градусів і йдеш до офісу пішки.","need":"case","facts":{"temperature_c":{"value":-8,"quote":"мінус вісім","derived":false},"intent":{"value":"context_optimal","quote":"до офісу","derived":true}},"story":[{"text":"She mentions a temperature of minus eight degrees.","about":"temperature_c","quote":"мінус вісім"},{"text":"She is walking to the office.","about":"movement","quote":"пішки"}]}
```

## Відповідь жінці та наступний стан
```json
{
 "reply": "Розумію, що сьогодні мінус вісім градусів і йдеш до офісу пішки.",
 "need": "case"
}
```

## Поля паспорта (непорожні)
- `намір[0]` = "context_optimal"; опора: «до офісу»; джерело: вивела
- `температура` = -8; опора: «мінус вісім»; джерело: її_слова
- `опис_дня` = [{"текст": "She mentions a temperature of minus eight degrees.", "про": "temperature_c", "уривок": "мінус вісім"}, {"текст": "She is walking to the office.", "про": "movement", "уривок": "пішки"}]; опора: «['мінус вісім', 'пішки']»; джерело: вивела
