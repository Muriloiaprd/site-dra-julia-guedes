# Monorepo C:\Cloude Code

Regras que valem para todos os projetos desta pasta. Responda sempre em português.

## Projeto novo entra no Hangar Control

Todo projeto novo criado aqui **precisa ser cadastrado no Hangar Control** (a central dos projetos, em `Hangar-Control/`), logo depois de criar a pasta. Não existe tela de cadastro no Hangar: a entrada é só pela API local.

```powershell
$t = Get-Content "C:\Cloude Code\Hangar-Control\dados\token-api.txt"
$corpo = @{ nome = "Meu App"; proposito = "Do que se trata"; pasta = "C:\Cloude Code\meu-app" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:5055/central/api/planetas" -Headers @{ "X-Hangar-Token" = $t } -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($corpo))
```

- Campos aceitos (rotas, composição, manual, cor): `Hangar-Control/README.md`, seção "Cadastrar um projeto novo".
- O token nunca aparece em resposta, log ou commit.
- Se o Hangar não estiver ligado, ligue com `explorer.exe "C:\Cloude Code\Hangar-Control\iniciar_hangar.bat"` e tente de novo.
