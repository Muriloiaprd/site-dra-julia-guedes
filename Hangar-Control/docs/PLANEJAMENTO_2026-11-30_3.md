# Hangar: 6 detalhes de movimento inspirados em 60fps.design, beui.dev e iconly.design

> Planejamento de 2026-11-30 (o terceiro do dia), aprovado no mesmo dia ("Todas as 6").
>
> **Andamento:**
> - Fase 1 feita: números que contam, ilha, check e estado vazio. A folha que segue o dedo (item 4) também entrou aqui, no mesmo efeitos.js.
> - Fase 2 feita: segure para desligar (testado com o envio interceptado: toque rápido bloqueado, 1,5 s envia) e anel da contagem.
> - Fase 3 feita: planeta que vira a ficha (@view-transition + planeta voador; sem suporte, zoom de antes).
> - **Planejamento FECHADO em 2026-11-30.** Falta você sentir as animações no iPhone (a transição pede iOS 18.2+).

## Contexto
Você pediu para eu abrir os sites de um post de design com IA e aplicar o que servisse no Hangar.

- Nenhum dos três sites se instala no Hangar:
  - o beui.dev é feito para React, e o Hangar é Flask com JavaScript puro;
  - o iconly.design é uma galeria paga de ícones de outras marcas;
  - o 60fps.design é uma coleção de animações de apps reais.
- Por isso, as ideias são reescritas no estilo do Hangar, sem biblioteca nova e sem custo.
- Tudo respeita o "Reduzir movimento" do iPhone e funciona em 390 px e no PC.

## Fase 1: números que contam, mensagem "ilha" e confirmações animadas
1. **Números que contam ao abrir.** Referência: Counter e Ticker do 60fps; Context Meter do beUI.
   - O placar do Sistema e as porcentagens dos recursos na ficha sobem de 0 até o valor em cerca de 0,9 s.
   - As barras dos recursos enchem junto.
2. **Mensagem estilo "ilha" no topo.** Referência: Dynamic Island e Toast do beUI.
   - Os avisos ("Agente salvo", "Agendado…") viram uma pílula fixa que desce do topo e some sozinha: 4 s se der certo, 8 s se der erro.
   - Tocar fecha. Hoje a mensagem é uma caixa que empurra a página.
3. **Confirmações animadas.** Referência: Success State e Checkmark do 60fps.
   - Na mensagem de sucesso, um "check" se desenha.
   - As telas sem dados ganham um ícone de órbita vazia.
- Arquivo novo: `hangar/static/js/efeitos.js`, carregado no `base.html`. O resto é CSS.

## Fase 2: folha que segue o dedo e "segure para desligar"
4. **Folha que segue o dedo.** Referência: Bottom Sheet e Drag do 60fps.
   - O pop-up da Composição e a folha da Energia acompanham o dedo para baixo e fecham se passar de cerca de 90 px (ou se o movimento for rápido).
   - Se o movimento for curto, a folha volta para o lugar.
   - Quando o conteúdo está rolado, o gesto não atrapalha a rolagem.
5. **Segure para desligar.** Referência: Long Press e Hold do 60fps.
   - Na Energia, o botão "agora" só confirma depois de segurado por 1,5 s, com um anel enchendo.
   - Soltar antes cancela e mostra "Segure para confirmar".
   - A contagem de 30 s vira um anel que esvazia.

## Fase 3: planeta que vira a ficha
6. **Transição contínua.** Referência: Shared Element do 60fps.
   - Ao tocar num planeta do Sistema, ele cresce até virar o planeta do cabeçalho da ficha.
   - Usa as transições entre páginas do navegador (Chrome 126+ e Safari 18.2+).
   - Onde não houver suporte, continua o zoom de hoje.

## Como conferir
- `uv run pytest` e `ruff check`.
- Prévia no `hangar-dev` em 390 px e 1440 px:
  - números contando;
  - a ilha aparecendo e sumindo;
  - o check desenhado;
  - arrastar a folha para fechar;
  - segurar e soltar o botão da Energia sem chegar a desligar;
  - a transição do planeta.
- Cada fase termina com commit e push, fluxograma atualizado e o Hangar religado.
