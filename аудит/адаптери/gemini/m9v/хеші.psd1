# Очікувані SHA-256 файлів обгортки — єдине місце для скриптів m9v. Рядки тут мають збігатися з таблицею «Хеші файлів»
# у ../НАЛАШТУВАННЯ.md (стенд `перевірка/сценарії_m9v.sh` звіряє). Міняється разом із таблицею (PR, що чіпає обгортку).
@{
    'wrapper_update.ps1' = '45F254E5CB2FB7D882BBB9CE7CA121988FDF23BACCFE65CB67A4CA3B3F426FE7'
    'wrapper_probe.ps1'  = '01BC164D836CD62FA26C5C0F4574A0DADC171BE7E35B0E46DDE01088FE685F3A'
    'wrapper_chain.ps1'  = 'DA946ACEB9D787E67C50840C236E8BBFCCFAF9D2953AAF1AFFA129B77D904B2D'
    'wrapper_health.ps1' = '2125B58A748D58D1C5B8ACF27837BF8154DC302918AC9931A52EF6718610220A'
    'gemini_run.ps1'     = '47729AD9288AB6909DFAF2FB481E3AE79672647A35C09D7D1F794AFA95E83F00'
    'gemini_publish.ps1' = '2B3342C72CC773420B9E8A9F98B02111324F7D12B971294ED20A056DA18829FD'
    # Інсталятор Codex (9741) закріплено за релізом: install.ps1 — файл релізу https://releases.openai.com/codex/releases/<CodexRelease>/install.ps1
    # (незмінний URL; той самий sha256 віддає https://chatgpt.com/codex/install.ps1 — редирект на releases.openai.com — і публікує реліз
    # openai/codex). 2_під_gemini.ps1 -WithCodex виконує його лише при збігу CodexInstaller і ставить саме цей реліз (-Release), коли codex нема
    # чи `codex --version` не дорівнює CodexRelease.
    # Оновити Codex = новий PR: нова версія, новий хеш (докази — у PR). Порожній хеш — інсталятор не виконується.
    CodexRelease         = '0.169.1'
    CodexInstaller       = '365F40F3D0FE417388B8F75333D66657481D86769E2EAFED29967921B928484F'
    'gemini_watch.ps1'   = '3F02DC6D522166CD9580B579143E35C32A9931168C1B1191A7771A040E7ED920'
    'queue_lanes.ps1'    = 'F53E85A72A374EA96F005FA468F1ADF166F82B10E9F45F0879F0FA85A4863B95'
    'claude_run.ps1'     = '208944050C6A88475FC34DFE71916CAC2B95BF17A1371EB5704CF7872913551D'
}
