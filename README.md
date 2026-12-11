<div align="center">

# LivePulse AI

**Inteligência artificial aplicada ao monitoramento operacional de transmissões esportivas.**

*Transformando a voz da torcida em inteligência operacional.*

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-3.1_Flash--Lite-4285F4?style=flat-square&logo=googlegemini&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![Status](https://img.shields.io/badge/Status-PoC_conclu%C3%ADda-34D399?style=flat-square)

</div>

## Sobre o projeto

O LivePulse AI é uma prova de conceito desenvolvida para explorar a aplicação de inteligência artificial no monitoramento de transmissões esportivas de grande escala. A proposta foi concebida para o desafio de Tecnologia do programa de estágio Outra Liga, da LiveMode, considerando oportunidades para a Copa do Mundo Feminina de 2027 e outras transmissões.

Chats ao vivo concentram manifestações espontâneas da audiência, incluindo reações à partida, feedback sobre a produção e relatos de problemas de áudio, vídeo, travamento e sincronização. O volume e a natureza não estruturada dessas mensagens podem dificultar a identificação de sinais operacionais relevantes.

O projeto propõe uma camada complementar ao monitoramento tradicional de infraestrutura: interpretar a experiência relatada pelos espectadores, identificar concentrações de possíveis falhas e disponibilizar alertas rastreáveis para investigação humana. Trata-se de uma oportunidade explorada na PoC, não de um diagnóstico dos processos internos da LiveMode.

> Enquanto a infraestrutura informa como a transmissão está funcionando, o LivePulse ajuda a entender como ela está chegando ao público.

## Funcionalidades

- Integração com a YouTube Data API v3 para identificação de transmissões, chats ativos e coleta paginada de mensagens.
- Classificação semântica em oito categorias e identificação de sentimento por meio do Gemini 3.1 Flash-Lite.
- Processamento em lotes, saída JSON estruturada, validação com Pydantic e retentativas com exponential backoff para erros HTTP 503.
- Comparação quantitativa com um classificador baseado em palavras-chave.
- Geração reprodutível de transmissões sintéticas com cenários de normalidade, picos esportivos e falhas técnicas.
- Monitoramento em janelas de um minuto, com regras determinísticas de abertura, manutenção e encerramento de alertas.
- Rastreabilidade por meio das mensagens que fundamentam cada alerta.
- Dashboard interativo com replay offline e resultados experimentais, sem novas chamadas às APIs durante a visualização.

## Arquitetura

A solução utiliza uma arquitetura híbrida: o modelo de linguagem interpreta as mensagens, enquanto o motor analítico aplica regras explícitas para gerar alertas.

```mermaid
flowchart TD
    A[Chat público do YouTube] --> B[Coleta e validação estrutural]
    C[Dados sintéticos] --> D[Classificador Gemini]
    B -. Integração operacional futura e autorizada .-> D
    D --> E[JSON validado e classificações CSV]
    E --> F[Motor de monitoramento Python]
    F --> G[Alertas e evidências]
    G --> H[Dashboard Streamlit: replay offline]
    H --> I[Investigação humana]
    J[Rótulos de referência] --> K[Avaliação experimental]
    E --> K
    F --> K
```

A coleta real e o pipeline sintético foram validados separadamente. A conexão contínua entre chat real, IA e alertas ainda não foi implementada nem validada em produção.

### Classificação semântica

| Categoria | Finalidade |
|---|---|
| `problema_audio` | Ausência, distorção, chiado ou volume inadequado de áudio |
| `problema_video` | Problemas de qualidade visual, excluindo congelamento |
| `travamento` | Congelamento, buffering ou interrupção da reprodução |
| `sincronizacao` | Desalinhamento temporal entre áudio e vídeo |
| `feedback_transmissao` | Elogios ou críticas à produção e à equipe de transmissão |
| `reacao_partida` | Reações aos acontecimentos esportivos |
| `oportunidade_conteudo` | Pedidos e sugestões de conteúdos |
| `outros` | Mensagens fora das categorias anteriores |

O modelo retorna `message_id`, `predicted_category` e `sentiment` em formato estruturado. A classificação esperada não é enviada ao Gemini durante a avaliação.

### Motor de detecção de incidentes

Cada janela de um minuto é analisada por categoria técnica. Um alerta é aberto quando **ambos** os critérios são atendidos:

- Pelo menos 10 relatos da mesma categoria técnica.
- Pelo menos 10% das mensagens da janela pertencem àquela categoria.

O alerta permanece ativo enquanto os critérios são satisfeitos e é encerrado na primeira janela observada abaixo dos limites. Janelas sem mensagens não confirmam recuperação. O encerramento representa a redução dos relatos, e não a confirmação de que a falha foi resolvida.

Os limites são experimentais e foram definidos para os cenários simulados; uma implantação real exige calibração.

## Interface

### Monitor operacional

Replay de 30 minutos com indicadores acumulados, evolução das categorias técnicas, volume de mensagens e alertas ativos. O controle temporal restringe a visão operacional às janelas já concluídas.

![Monitor operacional ao final da transmissão simulada](docs/images/monitor-operacional.webp)

### Alertas e evidências

Histórico de abertura, manutenção e encerramento dos alertas, com mensagens sintéticas que sustentam a sinalização. No minuto 13, por exemplo, o alerta de áudio foi aberto após 20 relatos em uma janela de 60 mensagens (33,3%).

![Alerta de áudio e evidências no minuto 13](docs/images/alertas-evidencias.webp)

### Validação experimental

Visão retrospectiva das métricas de classificação e dos testes controlado e integrado do motor de alertas. Os rótulos de referência são utilizados para avaliação, não como entrada do monitor integrado.

![Comparação experimental entre Gemini e palavras-chave](docs/images/validacao-experimental.webp)

## Metodologia e resultados

### 1. Validação da ingestão

A integração com o YouTube foi testada em transmissões públicas da CazéTV. Foram coletadas **203 mensagens reais**, com quatro campos, sem valores ausentes detectados e sem IDs duplicados. A amostra foi usada exclusivamente para validação da ingestão e da estrutura do arquivo, não nos experimentos de IA. Os dados reais não integram o repositório.

### 2. Avaliação da classificação semântica

Uma base de 200 mensagens sintéticas, criada com auxílio de IA e balanceada entre oito categorias (25 por categoria), foi utilizada para comparar o Gemini com um baseline simples de palavras-chave. Foram realizadas 10 chamadas em lotes de 20 mensagens, com 27,62 segundos de tempo total das requisições.

| Métrica | Gemini 3.1 Flash-Lite | Palavras-chave |
|---|---:|---:|
| Acurácia | **98,50%** | 51,50% |
| Precisão macro | **98,59%** | 62,79% |
| Recall macro | **98,50%** | 51,50% |
| F1-score macro | **98,50%** | 52,25% |
| Precisão técnica | **100,00%** | 78,67% |
| Recall técnico | **99,00%** | 59,00% |
| F1-score técnico | **99,50%** | 67,43% |

O Gemini classificou corretamente 197 de 200 mensagens, contra 103 do baseline, uma diferença de **47 pontos percentuais de acurácia**. Na identificação binária de relatos técnicos, reconheceu 99 de 100 relatos, sem falsos positivos, enquanto o baseline reconheceu 59 e gerou 16 falsos positivos.

As três divergências da IA envolveram manifestações genéricas de emoção e uma menção implícita de dessincronização. A comparação é exploratória: o baseline foi desenvolvido após os resultados do Gemini serem conhecidos. A análise de sentimento não foi avaliada quantitativamente.

### 3. Monitoramento de uma transmissão simulada

A simulação contém 2.000 mensagens, 105 textos distintos e 167 relatos técnicos planejados, distribuídos ao longo de 30 minutos. Inclui quatro incidentes, reclamações pontuais e um pico de engajamento esportivo sem incidente.

Textos idênticos foram classificados uma única vez e as previsões foram reaproveitadas: seis chamadas em lotes, em vez das 100 previstas sem reaproveitamento, uma redução de 94% no número de chamadas planejadas (sem contar retentativas). O processamento registrou 74,01 segundos de tempo total das requisições na execução bem-sucedida.

| Indicador | Teste controlado (rótulos) | Teste integrado (Gemini) |
|---|---:|---:|
| Mensagens analisadas | 2.000 | 2.000 |
| Incidentes detectados | 4/4 | 4/4 |
| Alertas emitidos | 4 | 4 |
| Alertas sem correspondência | 0 | 0 |
| Janelas/categorias falso-positivas | 0 | 0 |
| Janelas/categorias falso-negativas | 0 | 0 |
| Atraso médio simulado de detecção | 60 s | 60 s |
| Atraso médio simulado de encerramento | 60 s | 60 s |

| Incidente | Início planejado | Fim planejado | Detecção | Encerramento |
|---|---:|---:|---:|---:|
| Áudio | 12:00 | 15:00 | 13:00 | 16:00 |
| Vídeo | 17:00 | 19:00 | 18:00 | 20:00 |
| Travamento | 21:00 | 23:00 | 22:00 | 24:00 |
| Sincronização | 25:00 | 27:00 | 26:00 | 28:00 |

O teste integrado reproduziu o desempenho do teste controlado neste cenário. Os 60 segundos correspondem ao fechamento da primeira janela elegível na linha do tempo simulada; não incluem latência da API, da ingestão ou da infraestrutura real.

## Tecnologias

| Tecnologia | Aplicação |
|---|---|
| Python | Orquestração, processamento e regras de negócio |
| Requests e YouTube Data API v3 | Integração e coleta de mensagens |
| Google Gen AI SDK / Gemini 3.1 Flash-Lite | Classificação semântica e sentimento |
| Pydantic | Validação de respostas estruturadas |
| Pandas | Tratamento, agregação e armazenamento tabular |
| Scikit-learn | Métricas de classificação e matrizes de confusão |
| Streamlit e Plotly | Interface interativa e visualizações |
| Python-dotenv | Gerenciamento local de credenciais |
| Git e GitHub | Controle de versão |

## Estrutura do projeto

```text
LivePulse-AI/
├── .streamlit/
│   └── config.toml
├── data/
│   ├── raw/                         # Dados reais locais (não versionados)
│   ├── synthetic/
│   │   ├── classification_test.csv
│   │   ├── broadcast_simulation.csv
│   │   ├── simulation_ground_truth.csv
│   │   ├── simulation_incidents.csv
│   │   └── simulation_scenarios.csv
│   └── processed/
│       ├── classified_messages.csv
│       └── broadcast_classified.csv
├── docs/images/                      # Capturas da interface com dados sintéticos
├── prompts/
│   └── classification.txt
├── results/
│   ├── metrics.csv
│   ├── comparison.csv
│   ├── report_*.csv
│   ├── confusion_*.csv
│   ├── errors_ai.csv
│   ├── monitor_controlado/
│   └── monitor_ia/
├── src/
│   ├── collection.py
│   ├── preprocessing.py
│   ├── classifier.py
│   ├── baseline.py
│   ├── evaluation.py
│   ├── simulation.py
│   └── monitor.py
├── .env.example
├── .gitignore
├── app.py
├── requirements.txt
└── README.md
```

## Como executar

### 1. Configuração local (Windows)

Na raiz do repositório, com Python 3.13 instalado (versão utilizada no desenvolvimento):

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

### 2. Executar o dashboard offline

Com as classificações sintéticas e os resultados experimentais versionados, **não é necessário configurar chaves de API** para visualizar o replay.

```cmd
python -m streamlit run app.py
```

Acesse `http://localhost:8501`.

### 3. Reproduzir os experimentos

Para realizar novas classificações, copie `.env.example` para `.env` e preencha a chave do Gemini e o modelo utilizado:

```dotenv
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.1-flash-lite
YOUTUBE_API_KEY=
```

Execute os comandos a partir da raiz do projeto:

```cmd
python src/classifier.py --teste
python src/classifier.py
python src/evaluation.py
python src/simulation.py
python src/simulation.py --classificar
python src/monitor.py --controlado
python src/monitor.py --ia
```

As classificações exigem disponibilidade e cota da API do Gemini. A geração da simulação, a avaliação de classificações já salvas e o monitoramento com arquivos existentes são locais. Novas execuções podem sobrescrever resultados anteriores e produzir classificações diferentes; preserve os arquivos originais para comparar experimentos.

A integração de coleta pode ser testada separadamente com `python src/collection.py`, utilizando uma chave da YouTube Data API v3 e o ID de uma transmissão autorizada com chat ativo. O script `src/preprocessing.py` valida a estrutura do CSV local. Respeite as políticas da plataforma; não envie mensagens reais ao classificador desta PoC.

## Limitações, privacidade e governança

- **Representatividade:** as bases de classificação e monitoramento são sintéticas, não amostras representativas da audiência real. Os 2.000 registros da simulação contêm apenas 105 textos distintos.
- **Metodologia:** o baseline é simples; os limiares de alerta foram definidos considerando os cenários simulados. São necessários testes independentes, novos cenários e calibração operacional.
- **Contexto e ambiguidade:** gírias, ironias, mensagens genéricas e mudanças de contexto podem afetar a interpretação. Reaproveitar classificações por texto não considera essas mudanças.
- **Latência e disponibilidade:** erros HTTP 503 impediram temporariamente a classificação da simulação, mesmo com retentativas. A execução posterior foi bem-sucedida, com variação relevante no tempo de resposta. O replay offline não mede desempenho em tempo real.
- **Privacidade:** credenciais, mensagens reais e capturas locais de desenvolvimento não são publicadas. Não coletar nomes de usuários reduz a exposição de dados pessoais, mas não garante anonimização. O uso operacional de dados reais depende das permissões aplicáveis, políticas do YouTube e requisitos de proteção de dados.
- **Validação humana:** os alertas representam sinais relatados pela audiência, não diagnósticos confirmados nem decisões automatizadas sobre a transmissão.

## Trabalhos futuros

- Integrar a ingestão contínua de mensagens com o classificador, mediante autorização e conformidade com as políticas aplicáveis.
- Calibrar limites com dados operacionais e investigar picos ambíguos, spam e mensagens coordenadas.
- Adotar filas de processamento, cache com contexto e estratégia de contingência para indisponibilidade do modelo.
- Integrar alertas aos sistemas de observabilidade e aos fluxos de investigação da equipe técnica.
- Avaliar latência ponta a ponta, custos, escalabilidade e desempenho em um piloto autorizado.

## Referências técnicas

- [YouTube Data API — liveChatMessages.list](https://developers.google.com/youtube/v3/live/docs/liveChatMessages/list)
- [Políticas para desenvolvedores da API do YouTube](https://developers.google.com/youtube/terms/developer-policies)
- [Gemini API — Structured Outputs](https://ai.google.dev/gemini-api/docs/structured-output)
- [Documentação do Streamlit](https://docs.streamlit.io/)

---

**Status:** prova de conceito concluída, com validação experimental em dados sintéticos e replay offline. Não é um produto em produção nem uma solução oficial da LiveMode.
