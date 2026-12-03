# Очікувані SHA-256 файлів обгортки — єдине місце для скриптів m9v. Рядки тут мають збігатися з таблицею «Хеші файлів»
# у ../НАЛАШТУВАННЯ.md (стенд `перевірка/сценарії_m9v.sh` звіряє). Міняється разом із таблицею (PR, що чіпає обгортку).
@{
    'wrapper_update.ps1' = '45F254E5CB2FB7D882BBB9CE7CA121988FDF23BACCFE65CB67A4CA3B3F426FE7'
    'wrapper_probe.ps1'  = '85116D04C22EB64CBFF52E66BCEAE9B1091577A889EDD58A8B634093A82BDBC6'
    'wrapper_chain.ps1'  = 'E41B7041C50F267A4EBC3C7D2E5859512BA0B6DDCE193B0EFD863CAA50AFCFEC'
    'wrapper_health.ps1' = '8A251F7F93704DAE6E30939995CCA29BC81D48DD452DA93BE41C155D058C4EEF'
    'gemini_run.ps1'     = '46800696F27C2FAD8FF791C48191D02452E8A4ECF674E22813BEFC3210FDEB0D'
    'gemini_publish.ps1' = '95152B7F6DE2772F80D14193C63214329EB467249D4A380818A6150787E4A4E1'
    # Інсталятор Codex (9741) закріплено за релізом: install.ps1 — файл релізу https://releases.openai.com/codex/releases/<CodexRelease>/install.ps1
    # (незмінний URL; той самий sha256 віддає https://chatgpt.com/codex/install.ps1 — редирект на releases.openai.com — і публікує реліз
    # openai/codex). 2_під_gemini.ps1 -WithCodex виконує його лише при збігу CodexInstaller і ставить саме цей реліз (-Release), коли codex нема
    # чи `codex --version` не дорівнює CodexRelease.
    # Оновити Codex = новий PR: нова версія, новий хеш (докази — у PR). Порожній хеш — інсталятор не виконується.
    CodexRelease         = '0.169.1'
    CodexInstaller       = '365F40F3D0FE417388B8F75333D66657481D86769E2EAFED29967921B928484F'
    'gemini_watch.ps1'   = '3F02DC6D522166CD9580B579143E35C32A9931168C1B1191A7771A040E7ED920'
    'queue_lanes.ps1'    = 'D222A2B63CD1022FCD55597594A0864D36FEB49742C8CE24CB45C5AC1B43CCD2'
    'claude_run.ps1'     = '501C5CA2B82D71529DC8D36A12F5FB4D2130512F800C6DB9B06F64C7FDDD9327'
}
