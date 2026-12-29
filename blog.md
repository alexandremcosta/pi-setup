# Como uso o Pi para programar localmente com Muse e Qwen4

*29 de dezembro de 2026*

Eu queria parar de perder decisões no meio de sessões longas de programação. Depois de várias rodadas de edição, o agente às vezes voltava a usar uma API que já tínhamos descartado. Minha primeira ideia foi trocar de modelo. A mudança mais útil no fluxo foi decidir **o que precisa sobreviver à conversa**.

Hoje trabalho num MacBook Air M5 com 32 GB de memória. O [Pi](https://pi.dev/) coordena o trabalho, edita os arquivos e roda as verificações. O oMLX serve os dois modelos em `http://localhost:8000/v1`, um de cada vez.

| Quando | O que uso |
|---|---|
| Trabalho diário | Muse Glimmer 1.5 com esforço `low` |
| Segunda tentativa independente | Qwen4 35B-A3B com esforço `high` |
| Pesquisa ou planejamento, quando preciso | Claude CLI |
| Revisão independente do diff | Codex CLI |

## Como desenvolvo uma funcionalidade

Suponha que eu queira corrigir a paginação de pedidos no Phoenix. Começo no Pi com um pedido que dá para verificar.

> Reproduza o problema de pedidos duplicados entre páginas. Inclua pedidos com o mesmo horário e de organizações diferentes. Escreva um teste que falhe, corrija a consulta Ecto e rode os testes relevantes.

O Pi abre com o Muse. Se a mudança for pequena, faço tudo nessa sessão e reviso o diff. Se houver uma dúvida de arquitetura, peço ao Pi que chame o Claude CLI para pesquisar ou planejar. O Claude grava `research.md` ou `plan.md` e encerra. O Pi lê o arquivo, confere as sugestões no código atual e implementa.

Se o Muse insistir numa solução errada, confiro o caso que falhou e salvo um resumo em `HANDOFF.md`. Abro **uma sessão nova**, uso `/model` para selecionar `qwen4` e faço uma segunda tentativa. Trocar de modelo na mesma sessão preserva o histórico, inclusive as premissas erradas.

Com o diff pronto, posso pedir uma revisão ao Codex CLI. Ele grava os achados em `review.md` e encerra. O Pi verifica cada apontamento, aplica as correções aceitas e roda os testes novamente. Se os dois modelos locais travarem, também posso recorrer ao Claude ou ao Codex para analisar o problema. Só envio material privado à nuvem com autorização explícita.

## Skills e memória

O fluxo usa as ferramentas nativas do Pi para ler, editar, escrever e executar comandos. **Nenhuma skill personalizada é necessária.** As instruções gerais ficam em `~/.pi/agent/AGENTS.md`. O `AGENTS.md` de cada projeto registra convenções duradouras, como os comandos de teste e as regras de isolamento entre organizações.

Já o `HANDOFF.md` registra onde parei. Para a paginação, um bom resumo seria:

> A consulta deve filtrar pela organização e ordenar por horário e ID, ambos decrescentes. Já descartamos usar só o horário porque há empates. O teste de isolamento passa. Falta verificar a segunda página quando três pedidos têm o mesmo horário.

Os dois modelos têm janela configurada de 131.072 tokens e saída máxima de 32.768. O Pi compacta automaticamente ao passar de **81.920 tokens**, com reserva de 49.152 e meta de preservar 20.000 tokens recentes. Antecipei a compactação porque o Muse levou cerca de 12 minutos para processar 128 mil tokens sem cache. Esse limite é uma escolha prática. Se o agente voltar a repetir um erro, não espero chegar nele.

## Como chegamos a essa escolha

Começamos com HumanEval e LiveCodeBench. Depois testamos requisitos alterados, históricos acumulados, leituras de arquivos e compactação no próprio Pi. Os dois modelos passaram nas sessões longas simuladas, mas isso ainda não respondia qual deles entregaria uma correção mais rápido.

A comparação decisiva usou **dez tarefas complexas e três pequenas** em projetos sintéticos de Elixir, Phoenix, Ecto e Oban. Cada modelo teve uma tentativa por tarefa, com até duas rodadas de correção. Executamos os testes em ambiente isolado, com casos visíveis e ocultos. Definimos o desempate antes da execução e avaliamos a qualidade dos patches de forma parcialmente cega.

Nas dez complexas, os dois passaram em sete. O Qwen4 acertou mais de primeira, cinco contra três. **O Muse terminou o conjunto em 34 minutos, contra 3h18 do Qwen4.** Nas pequenas, a mediana foi de 34 segundos para ambos.

Por isso começo pelo Muse. Mantenho o Qwen4 porque ele resolveu duas das três tarefas em que o Muse falhou. Essa complementaridade apareceu em tentativas independentes. Ainda preciso observar se ela se repete nos meus projetos reais.

[Protocolo](head2head.md) · [Resultados por tarefa](results/head2head-v1/report.md) · [Histórico dos benchmarks](benchmarks.md)
