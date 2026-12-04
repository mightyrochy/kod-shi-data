Прогін 1 — налаштована мовна модель приладу (`записати_сцену.py`: MamayLM).

#  mamaylm-gemma-3-12b-it-v2.0
- модель: `mamaylm-gemma-3-12b-it-v2.0`; response_format у тілі запиту: так (з голови, `дріт['response_format']`)
- спроба_1: HTTP 200, 49.45 с, вхід 8182 т, вихід 307 т, читач: {"прийнято": true, "поле": null, "причина": null}
- повтор: нема

## Сира відповідь (спроба 1)
```
{
  "reply": "Ок, зараз мінус вісім і ти йдеш на роботу. Записую.",
  "need": "case",
  "facts": {
    "temperature_c": {
      "value": -8,
      "quote": "мінус вісім",
      "derived": true
    },
    "goal": {
      "value": "express",
      "quote": "до офісу пішки",
      "derived": true
    },
    "goal_zones": {
      "value": [
        "legs"
      ],
      "quote": "пішки",
      "derived": true
    }
  },
  "stages": [
    {
      "quote": "мінус вісім, до офісу пішки",
      "part_of_day": "morning"
    }
  ],
  "refusals": [],
  "story": [
    {
      "text": "She's in deep frost walking to a weekday work occasion wearing an outfit that lets her move.",
      "about": "other",
      "quote": "мінус вісім, до офісу пішки"
    }
  ],
  "tool": {
    "name": "set_weather_feel","args":{"feel":"deep_frost"}}
}
```

## Відповідь жінці та наступний стан
```json
{
 "reply": "Ок, зараз мінус вісім і ти йдеш на роботу. Записую.",
 "need": "case",
 "tool": {
  "name": "set_weather_feel",
  "args": {
   "feel": "deep_frost"
  }
 }
}
```

## Поля паспорта (непорожні)
- `мета` = "express"; опора: «до офісу пішки»; джерело: вивела
- `мета_зони` = ["legs"]; опора: «пішки»; джерело: вивела
- `температура` = -8; опора: «мінус вісім»; джерело: вивела
- `опис_дня` = [{"текст": "She's in deep frost walking to a weekday work occasion wearing an outfit that lets her move.", "про": "other", "уривок": "мінус вісім, до офісу пішки"}]; опора: «['мінус вісім, до офісу пішки']»; джерело: вивела
