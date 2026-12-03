# Очікувані SHA-256 файлів обгортки — єдине місце для скриптів m9v. Рядки тут мають збігатися з таблицею «Хеші файлів»
# у ../НАЛАШТУВАННЯ.md (стенд `перевірка/сценарії_m9v.sh` звіряє). Міняється разом із таблицею (PR, що чіпає обгортку).
@{
    'wrapper_update.ps1' = 'F683986F7372E953B9AB6FA17200AAB0106615FFADB1889F8B3D7BF20EC13753'
    'wrapper_probe.ps1'  = '9BC5C5A1C9E80551B792EF8BD09870B4D0CF4F000C26DE45BD2065E47D90800A'
    'wrapper_chain.ps1'  = '2C898CF585D34F7C94C6F00D39A9F4B1FE8FAF57BA49C250E7DA267B06200314'
    'wrapper_health.ps1' = '2125B58A748D58D1C5B8ACF27837BF8154DC302918AC9931A52EF6718610220A'
    'gemini_run.ps1'     = '77D600951FF7B17FC1FB20BBAF945E1C81E3A1781DED4DF497BC47B3EE1AC1A6'
    'gemini_publish.ps1' = 'FFA89D06A3CBC000231FAC2F5EBAAFE8E1F2BA3917691A982488E5EC1BE39463'
    # Інсталятор Codex (9741) закріплено за релізом: install.ps1 — файл релізу https://releases.openai.com/codex/releases/<CodexRelease>/install.ps1
    # (незмінний URL; той самий sha256 віддає https://chatgpt.com/codex/install.ps1 — редирект на releases.openai.com — і публікує реліз
    # openai/codex). 2_під_gemini.ps1 -WithCodex виконує його лише при збігу CodexInstaller і ставить саме цей реліз (-Release), коли codex нема
    # чи `codex --version` не дорівнює CodexRelease.
    # Оновити Codex = новий PR: нова версія, новий хеш (докази — у PR). Порожній хеш — інсталятор не виконується.
    CodexRelease         = '0.169.1'
    CodexInstaller       = '365F40F3D0FE417388B8F75333D66657481D86769E2EAFED29967921B928484F'
    'gemini_watch.ps1'   = '3F02DC6D522166CD9580B579143E35C32A9931168C1B1191A7771A040E7ED920'
    'queue_lanes.ps1'    = '7ABAC76C88413DA8387A236A384ECB4EA6BD467AFB3CFD20C78DC223275E3F21'
    'claude_run.ps1'     = '1E457814EFC155DFAA1B7762B06D622C4702CB286A06D419012C323EA07F53A1'
}
