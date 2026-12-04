Прогін 2 — той самий `MODEL_MOVA`, заданий явно (налаштована модель приладу — теж MamayLM; прогін 1 — без явної змінної).

#  mamaylm-gemma-3-12b-it-v2.0
- модель: `mamaylm-gemma-3-12b-it-v2.0`; response_format у тілі запиту: так (з голови, `дріт['response_format']`)
- спроба_1: HTTP 200, 7.55 с, вхід 8182 т, вихід 384 т, читач: {"прийнято": false, "поле": "facts.occasion", "причина": "quote is not her verbatim words: 'в офісу'"}
- спроба_2: HTTP 200, 7.39 с, вхід 8226 т, вихід 358 т, читач: {"прийнято": true, "поле": null, "причина": null}
- повтор: {"field": "facts.occasion", "reason": "quote is not her verbatim words: 'в офісу'", "instruction": "Your previous answer was rejected: fix the named field and answer again by answer_schema."}

## Сира відповідь (спроба 1)
```
{
  "reply": "Окей. Так, температура -8 градусів і ти йдеш в офіс пішки.",
  "need": "case",
  "facts": {
    "occasion": {
      "value": "work",
      "quote": "в офісу",
      "derived": true
    },
    "weather_band": {
      "value": "deep_frost",
      "quote": "мінус вісім",
      "derived": false
    },
    "movement": {
      "value": "walk",
      "quote": "до офісу пішки",
      "derived": true
    }
  },
  "stages": [
    {
      "quote": "мінус вісім, до офісу пішки"
    }
  ],
  "refusals": [],
  "story": [
    {
      "text": "She's going to work in the cold, minus eight degrees Celsius, and she will be walking.",
      "about": "occasion",
      "quote": "в офісу"
    },
    {
      "text": "The temperature is a deep frost at minus 8C.",
      "about": "weather_band",
      "quote": "мінус вісім"
    },
    {
      "text": "She's going to walk to the office in this weather.",
      "about": "movement",
      "quote": "до офісу пішки"
    }
  ],
  "tool": {
    "name": "save_scenario",
    "args": {
      "as_new": true
    }
  }
}
```

## Сира відповідь (спроба 2, після повтору)
```
{
  "reply": "Ти кажеш, зараз -8°C і ти йдеш пішки на роботу.",
  "need": "case",
  "facts": {
    "occasion": {
      "value": "work",
      "quote": "до офісу",
      "derived": true
    },
    "temperature_c": {
      "value": -8,
      "quote": "мінус вісім",
      "derived": false
    },
    "intent": {
      "value": "context_optimal",
      "quote": "до офісу пішки",
      "derived": true
    }
  },
  "stages": [
    {
      "quote": "мінус вісім, до офісу пішки",
      "place": "office_corporate"
    }
  ],
  "refusals": [],
  "story": [
    {
      "text": "It's -8°C and she is walking to work.",
      "about": "weather_band",
      "quote": "мінус вісім"
    },
    {
      "text": "It’s minus 8 C and she has a job in an office and will be getting there on foot.",
      "about": "occasion",
      "quote": "до офісу пішки"
    }
  ],
  "tool": {
    "name": "set_weather_feel",
    "args": {
      "feel": "deep_frost"
    }
  }
}
```

## Відповідь жінці та наступний стан
```json
{
 "reply": "Ти кажеш, зараз -8°C і ти йдеш пішки на роботу.",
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
- `подія` = "work"; опора: «до офісу»; джерело: вивела
- `намір[0]` = "context_optimal"; опора: «до офісу пішки»; джерело: вивела
- `температура` = -8; опора: «мінус вісім»; джерело: її_слова
- `опис_дня` = [{"текст": "It's -8°C and she is walking to work.", "про": "weather_band", "уривок": "мінус вісім"}, {"текст": "It’s minus 8 C and she has a job in an office and will be getting there on foot.", "про": "occasion", "уривок": "до офісу пішки"}]; опора: «['мінус вісім', 'до офісу пішки']»; джерело: вивела
