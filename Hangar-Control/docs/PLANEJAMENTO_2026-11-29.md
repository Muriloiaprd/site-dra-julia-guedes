# Hangar Control: a central dos meus projetos

> Planejamento de 2026-11-29. Porta local definida: **5055** (a 5050 já tem um serviço UDP nesta máquina).
>
> **Andamento (2026-11-29 e 30):**
> - Fase 0 feita: servidor na 5055 e `/central` publicado na 8443, com o Controle intacto na raiz.
> - Fase 1 feita e aprovada: motor orbital, ficha com anéis e luas, modo lista, movimento reduzido.
> - Fase 2 feita: cadastro em SQLite (`dados/hangar.db`, fora do Git) com os 4 projetos atuais semeados, só com dados de cadastro e sem números inventados. Novo planeta (com animação de nascimento), Editar ficha (rotas, recursos à mão, composição, manual, status), missões clicáveis, registro de voo automático, exclusão com confirmação, CSRF e conferência de Origin.
> - Regra ajustada na Fase 2: só rota de **produção** (internet) "cai" e gera alerta. Serviço do PC (iPhone/local) desligado aparece como "desligado", sem alerta, e a órbita interna passa a ser "no ar agora".
> - Fase 3 feita: varredura da pasta. Composição detectada (framework e banco primeiro, com versão), nomes das variáveis do .env (nunca os valores) e portas declaradas. Botão "Varrer pasta" e prévia da composição no Novo planeta.
> - Fase 4 feita: coletas de Git (commits da semana, último commit, arquivos pendentes, commits novos no registro de voo) e de rotas (produção cai só depois de 2 falhas; serviço do PC liga/desliga na hora). Agenda em segundo plano no servir.py (rotas a cada 5 min, Git e varredura a cada 1 h), botão "Coletar agora" e tela Registro de voo geral.
> - 2026-11-29: o Dunilo.GG foi apagado de vez a pedido do dono (pasta Site Draft Lol). Saiu do Hangar e da carga inicial, e o item 2 das melhorias (segunda API key do Neon) deixa de existir.
> - Fase 5 feita (2026-11-30): Neon pela API comum (`/projects`, `/projects/{id}`, `/branches`).
>   - Três anéis por banco: armazenamento da branch principal vs. o limite dela, transferência e computação do mês vs. o plano grátis (5 GB e 100 CU-h).
>   - O planeta cresce com o banco. Histórico em gráfico ao tocar no anel, lista de branches (com as esquecidas), data de renovação da cota.
>   - Liga sozinho pelo nome ou pela pasta; dá para escolher em Editar ficha. Projeto apagado no Neon desliga sozinho. Cruzar 80%/95% vai para o registro de voo.
>   - A chave é lida do `.env` na hora: sem chave, a agenda confere de novo a cada minuto.
>   - A Vercel saiu do plano (era só para o Dunilo).
>   - Primeira medição real: Kactus 16% do armazenamento e 49% da computação; Finanças 3%. O projeto "Hangar Control" que apareceu no Neon ficou ligado ao planeta Hangar, vazio.
> - Fase 6 feita: tela Controle.
>   - Regras ajustáveis: amarelo/vermelho em %, dias para "parado", falhas para "caiu".
>   - Alertas guardados com chave estável: abrem uma vez, fecham sozinhos e avisam de novo só se piorarem.
>   - Aviso de coleta velha; estado de cada coleta com botão "Rodar".
> - Fase 7 feita: Web Push no iPhone.
>   - Chaves VAPID geradas pelo Hangar e guardadas no `.env`.
>   - Botões ativar/desativar e mandar teste; um push por alerta novo; resumo semanal no domingo às 20h.
>   - Falta só você tocar em "Ativar avisos" no iPhone, com o app instalado.
> - Fase 8 feita: o Hangar ficou autônomo.
>   - Atalho "Hangar Control" na Inicialização do Windows, criado pelo `instalar_inicio.bat` rodado via Explorer (o app Claude grava numa pasta virtual). Se já houver um Hangar na porta, o novo sai sozinho.
>   - Log em `dados/hangar.log`; backup diário em `backups/` (guarda 14).
>   - Fontes guardadas no app (OFL), sem Google Fonts.
>   - API local `POST /central/api/planetas` com token em `dados/token-api.txt`, e a regra na memória do Claude: "projeto novo nasce no Hangar".
> - **Planejamento FECHADO em 2026-11-30.** Todas as fases (0 a 8) foram feitas.

## Contexto
Seus projetos (Kactus, Mago das Finanças, Dunilo.GG, Site Dra. Julia) estão espalhados: banco no Neon, deploy na Vercel, portas do Tailscale. Não existe um lugar que diga, de cada um, o que é, com o que foi feito, onde acessa, como roda hoje e se está faltando recurso. O **Hangar Control** junta tudo isso num só lugar. Os números vêm sozinhos quando dá, e os avisos chegam na tela e no iPhone.

Decidido com você:
- Roda no PC e abre no iPhone pelo Tailscale, como PWA. Custo zero.
- A coleta é automática quando há API; o resto você preenche à mão.
- Avisos: recurso acabando, site fora do ar, projeto parado e push no iPhone.
- App separado, em `https://murilo.tailf0dcb1.ts.net:8443/central`. O Kactus Controle continua na raiz da 8443, sem mudança.
- Visual escolhido: **F · Sistema orbital**.

## O que a pesquisa mostrou (por que construir em vez de instalar)
| Ferramenta parecida | O que faz bem | Por que não resolve sozinha |
|---|---|---|
| Homepage / Homarr / Dashy / Glance | Painel de atalhos com widgets de status | São lançadores de links: não guardam propósito, tecnologias, pendências nem histórico de recurso. Rodam em Docker, que **não funciona nesta máquina**. |
| Uptime Kuma / Gatus | Monitoram se o site está no ar e avisam | Só fazem o "está no ar?". Também pedem Docker ou Node pesado. |
| Backstage / Port / Cortex | Catálogo de software com tecnologias e links | Feitos para empresas. O Backstage come GBs de RAM. |

A sua ideia junta catálogo, monitor e medidor de recursos. Essas ferramentas vendem cada parte separada e grande demais. Um app pequeno feito sob medida fica mais leve e é o único que roda sem Docker. Do que já existe, vale copiar três coisas: a faixa de atenção do Homarr, a regra de "2 falhas seguidas" do Gatus e o catálogo do Backstage.

## Melhorias em relação ao primeiro plano
1. **Neon pela API certa.** A API de consumo dá 403 no plano grátis. Conferi na sua conta que a API comum já basta:
   - `GET /projects/{id}` traz o limite de **1 GB** por branch e a data em que a cota renova (`quota_reset_at`).
   - `GET /projects/{id}/branches` traz `logical_size`, `compute_time_seconds` e `data_transfer_bytes`. O Kactus está hoje em 161 MB de 1 GB e em 250 MB de 5 GB de transferência.
   - Essa consulta não acorda o banco.
   - Também mostra as branches esquecidas: o Kactus tem duas arquivadas.
2. **O Dunilo.GG não está na mesma conta Neon**, que só tem Kactus e Gestao-Financeira. Ele precisa de uma segunda API key ou fica com medição manual.
3. **Tailscale com caminho.** Publicar com `--set-path=/central http://127.0.0.1:5055/central`: o Tailscale corta o prefixo e devolve o do alvo, então nenhum link quebra.
4. **Tecnologias detectadas sozinhas.** O app lê `package.json`, `pyproject.toml` e `requirements.txt` a cada varredura, com as versões.
5. **"Como roda hoje" com dados reais:** os nomes das variáveis do `.env` (nunca os valores), as portas locais respondendo e o último commit, além do texto livre.
6. **Registro de voo automático:** linha do tempo por projeto com commits, quedas e voltas, saltos no banco e missões concluídas.
7. **Push no iPhone:** exige o app instalado na Tela de Início (iOS 16.4+) e a permissão dada com um toque. As chaves VAPID ficam fixas no `.env`.
8. **Resumo semanal:** push no domingo à noite (dá para desligar).
9. **Projeto novo já nasce cadastrado:** uma regra na memória do Claude manda cadastrar no Hangar, pela API local, todo projeto que ele criar.
10. **Aviso de coleta velha:** o Hangar só coleta com o PC ligado, então a tela mostra quando foi a última coleta (ex.: "há 9 h") em vez de números velhos como se fossem atuais.

## Design: Sistema orbital
O Hangar vira um **sistema solar dos seus projetos**: o sol é o Hangar e cada projeto é um planeta. Dá para ler de longe quem está vivo (girando), quem caiu (pulsando em vermelho) e quem parou (imóvel na órbita de fora).

### Linguagem visual (cada elemento significa um dado)
| No desenho | Significa |
|---|---|
| Planeta | Projeto. A cor é a identidade dele e fica a mesma em todas as telas. |
| Tamanho do planeta | Quanto ocupa no banco (em escala logarítmica, para nenhum sumir ou dominar a tela). |
| Velocidade da órbita | Atividade: commits dos últimos 7 dias. Sem commit, não gira. |
| Órbita (anel) | Estado: interna = no ar, do meio = desligado ou só local, externa tracejada = parado ou arquivado. |
| Halo vermelho pulsando | Alerta aberto (fora do ar, recurso ≥ 95%). Amarelo para ≥ 80%. |
| Anéis em volta do planeta (estilo Saturno) | Recursos. Cada anel é uma medida (armazenamento, transferência, computação) e o arco preenchido é o % usado. |
| Luas | Rotas (links). Lua acesa = respondendo; apagada = sem resposta. |
| Atmosfera em camadas | Composição: as tecnologias. |

### Telas
1. **Sistema (início):** sol, órbitas e planetas. Embaixo, um painel de vidro com o placar "girando · caiu · parado" e, se houver alerta, um cartão "Precisa de você" com a frase do problema. No topo: data e "última coleta há X min".
2. **Planeta (ficha do projeto):** ao tocar num planeta, a câmera dá zoom até ele (transição de uns 400 ms). Planeta grande com seus anéis de recurso e luas, e abaixo, em painéis de vidro:
   - propósito;
   - composição (as tecnologias);
   - anéis (recursos, com o gráfico do histórico ao tocar);
   - luas (links que abrem num toque);
   - manual de voo (como roda hoje);
   - missões (pendências em checklist);
   - registro de voo.
3. **Novo planeta (registrar):** escolhe a pasta, o app detecta a composição, você escolhe a cor e confirma. O planeta "nasce" entrando em órbita.
4. **Registro de voo geral:** linha do tempo de todos os projetos, com a cor de cada planeta.
5. **Controle (alertas e regras):** alertas abertos, regras (80/95%, 30 dias, 2 falhas), ativação do push e resumo semanal.

### Paleta e tipografia
- Fundo espacial índigo (#07061A → #1A1446) com estrelas discretas.
- Sol laranja (#FFE7A8 → #FF8A1F).
- Vermelho de alerta #E2392C e amarelo de atenção #D9B66A.
- Painéis em vidro (branco a 7%, borda a 14%, desfoque).
- Fontes Unbounded (títulos), Space Grotesk (texto) e JetBrains Mono (números), salvas no próprio app, sem internet.
- Tema só escuro, de propósito: é o espaço.

### Cuidados de UX (para o bonito não atrapalhar)
- **Alvos de toque de 44 px** em volta de cada planeta, mesmo os pequenos. Ao encostar o dedo, as órbitas desaceleram para facilitar o toque.
- **Botão "órbita / lista"**: a lista mostra os mesmos planetas em fileira, com os números, para quando você quiser ler rápido.
- Se o iPhone estiver com "Reduzir movimento" ligado (`prefers-reduced-motion`), os planetas ficam parados nas posições e os alertas são marcados sem pulsar.
- A animação pausa quando o app está em segundo plano, para não gastar bateria.
- Com muitos projetos, cada órbita distribui os planetas igualmente. Passando de cerca de 12 planetas, a órbita externa vira um "cinturão" com os arquivados agrupados.
- A cor nunca é a única pista: todo alerta também tem texto ("caiu", "parado 41d").

### Como desenhar
SVG + JavaScript puro, com um laço `requestAnimationFrame` próprio, sem biblioteca pesada. As posições saem dos dados, então a animação é só a rotação.

## Como vai ser feito
- Pasta `C:\Cloude Code\Hangar-Control` no monorepo. Planejamento em `Hangar-Control/docs/PLANEJAMENTO_2026-11-29.md`. Cada fase termina em commit + push.
- Python 3.12 + Flask + waitress + Jinja, como no Mago das Finanças. CSS e JS próprios, sem Bootstrap.
- SQLite local para o próprio Hangar (quem vigia o Neon não depende dele).
- **Segurança**
  - Escuta só em `127.0.0.1:5055` e é acessado só pela tailnet, nunca por Funnel.
  - Confere o `Origin` como `Kactus/apps/controle/kactus_controle/web.py` e usa o CSRF do Flask-WTF.
  - Os tokens (`NEON_API_KEY`, `VERCEL_TOKEN`, chaves VAPID) ficam só no `.env`.

**O que fica guardado:** projetos (nome, cor, propósito, status, pasta), composição, rotas (tipo e se é monitorada), manual de voo, missões, recursos (Neon, Vercel ou manual, com limite), medições (histórico), checagens de rota, eventos do registro de voo, alertas e inscrições de push.

**Coletas** (laço em segundo plano dentro do servidor)
| Dado | De onde | Frequência |
|---|---|---|
| Armazenamento, transferência e computação por branch | API do Neon: `/projects/{id}` e `/branches` | 6 h |
| Rota no ar? | GET com timeout de 10 s; 2 falhas seguidas = caiu | 5 min |
| Commits dos últimos 7 dias, último commit e alterações pendentes | `git -C "C:\Cloude Code" log -- <pasta>` | 1 h |
| Composição e versões | arquivos de pacote | 1 h |
| Último deploy (opcional) | API da Vercel | 6 h |

## Fases (cada uma com commit + push)
0. **Esqueleto e publicação:** Flask, `servir.py` com waitress na porta 5055 (base: `Gestao-Financeira/servir.py`), manifest, ícone e fontes locais. Publicar com `tailscale serve --bg --https=8443 --set-path=/central http://127.0.0.1:5055/central`. Conferir o iPhone em `/central` e o Controle na raiz.
1. **Motor orbital e sistema visual:** a tela Sistema com dados de mentira (tamanho, velocidade, órbita, halo, toque, desaceleração, modo lista, movimento reduzido) e a tela Planeta com anéis e luas. **Você aprova no celular antes de seguir.**
2. **Cadastro:** Sistema, Planeta e Novo planeta, já com dados reais e tudo editável.
3. **Varredura da pasta:** detecção da composição. Já entram os 4 projetos atuais, com os nomes das variáveis do `.env` e as portas.
4. **Coletas de rotas e Git**, mais o registro de voo. A velocidade e as luas passam a refletir o real.
5. **Neon (e Vercel):** escolher o projeto numa lista, anéis por recurso, branches esquecidas e gráfico do histórico.
6. **Controle:** regras de alerta, halos, cartão "Precisa de você" e aviso de coleta velha.
7. **Push no iPhone e resumo semanal.**
8. **Fechamento:**
   - iniciar junto com o Windows (padrão do `Kactus/apps/controle/kactus_controle/sistema.py`);
   - backup diário do SQLite;
   - README;
   - a regra na memória "projeto novo nasce no Hangar";
   - o endpoint local de cadastro.

## O que você vai precisar fazer
- Criar a API key do Neon e colar no `.env` (eu não digito tokens). Uma segunda key se o Dunilo estiver em outra conta.
- Opcional: token da Vercel.
- No iPhone: abrir `/central`, tocar em Compartilhar → Adicionar à Tela de Início e depois em "Ativar avisos".

## Como vamos conferir
- `pytest` para:
  - os coletores, com Neon, Vercel e HTTP simulados (incluindo o 403);
  - as regras de alerta: abre uma vez e fecha sozinho;
  - a detecção da composição;
  - o cálculo que transforma dados em tamanho, velocidade e órbita.
- Painel de prévia em 390 px:
  - tocar em planetas pequenos;
  - derrubar uma rota de teste e ver o halo vermelho e o cartão aparecerem;
  - ligar o movimento reduzido e o modo lista.
- No iPhone, com você: Fase 0 (abrir), Fase 1 (sentir a animação) e Fase 7 (push de teste).
- A cada fase: o Controle (:8443) e as Finanças (:10000) continuam funcionando.
