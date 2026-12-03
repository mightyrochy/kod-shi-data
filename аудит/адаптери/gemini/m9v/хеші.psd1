# Очікувані SHA-256 файлів обгортки — єдине місце для скриптів m9v. Рядки тут мають збігатися з таблицею «Хеші файлів»
# у ../НАЛАШТУВАННЯ.md (стенд `перевірка/сценарії_m9v.sh` звіряє). Міняється разом із таблицею (PR, що чіпає обгортку).
@{
    'wrapper_update.ps1' = 'F683986F7372E953B9AB6FA17200AAB0106615FFADB1889F8B3D7BF20EC13753'
    'wrapper_probe.ps1'  = '01BC164D836CD62FA26C5C0F4574A0DADC171BE7E35B0E46DDE01088FE685F3A'
    'wrapper_chain.ps1'  = 'DA946ACEB9D787E67C50840C236E8BBFCCFAF9D2953AAF1AFFA129B77D904B2D'
    'wrapper_health.ps1' = '2125B58A748D58D1C5B8ACF27837BF8154DC302918AC9931A52EF6718610220A'
    'gemini_run.ps1'     = 'A712C45278AD829CFACA82C943236CECEFF3A15992F0732FFBA956DB8A4B58C5'
    'gemini_publish.ps1' = '8150993E94C94D13903648589659C11D765CE86D3E296DBDD7523FE1859C7F0E'
    # Інсталятор Codex (9741) закріплено за релізом: install.ps1 — файл релізу https://releases.openai.com/codex/releases/<CodexRelease>/install.ps1
    # (незмінний URL; той самий sha256 віддає https://chatgpt.com/codex/install.ps1 — редирект на releases.openai.com — і публікує реліз
    # openai/codex). 2_під_gemini.ps1 -WithCodex виконує його лише при збігу CodexInstaller і ставить саме цей реліз (-Release), коли codex нема
    # чи `codex --version` не дорівнює CodexRelease.
    # Оновити Codex = новий PR: нова версія, новий хеш (докази — у PR). Порожній хеш — інсталятор не виконується.
    CodexRelease         = '0.169.1'
    CodexInstaller       = '365F40F3D0FE417388B8F75333D66657481D86769E2EAFED29967921B928484F'
    'gemini_watch.ps1'   = '3F02DC6D522166CD9580B579143E35C32A9931168C1B1191A7771A040E7ED920'
    'queue_lanes.ps1'    = '9112CE55FDB02A229D0194E4B56FEDD683CA0F0779A05E11CA5E03BE4361D864'
    'claude_run.ps1'     = '9E38C6516A082B93988335F6D43BB3D11E0A0C4F5D1CE71A85EF98CFAC0386B7'
}
