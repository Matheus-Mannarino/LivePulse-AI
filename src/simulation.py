import argparse
import random
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SYNTHETIC = ROOT / 'data' / 'synthetic'
PROCESSED = ROOT / 'data' / 'processed'
START = datetime(2027, 6, 24, 18, 0, tzinfo=timezone.utc)
VIDEO_ID = 'SIMULACAO_001'
SEED = 42

TEXTS = {
    'problema_audio': [
        'A voz do pessoal da cabine ficou baixinha demais',
        'O estádio dá pra ouvir mas os caras falando não',
        'Parece que desligaram o mic da narradora',
        'Minha caixa tá funcionando e não sai nada da live',
        'Ouve um apito agudo junto com a fala aí?',
        'Deu um estouro no som e ficou tudo quieto',
        'O mic da cabine tá falhando no meio das frases',
        'A fala só sai no lado esquerdo aqui',
        'O barulho de fundo tá cobrindo o que dizem',
        'Que som metálico horrível na transmissão',
        'A voz some e volta enquanto ela fala',
        'Não dá pra ouvir a entrevista com essa interferência',
    ],
    'problema_video': [
        'Os rostos ficaram todos borrados aqui na live',
        'O campo tá com umas manchas verdes e rosas',
        'Tem um quadrado cinza tampando parte do jogo',
        'A câmera do jogo perdeu o foco faz um tempo',
        'A transmissão parece um mosaico de pixels',
        'O vídeo ficou esbranquiçado do nada',
        'Tá passando uma faixa roxa no meio da tela',
        'Não consigo ler nem os números das camisas de tão ruim',
        'Só a parte de cima da imagem aparece aqui',
        'As cores do campo ficaram completamente invertidas',
        'O vídeo tá com sombras duplicadas em tudo',
        'A imagem do jogo tá sem definição nenhuma no PC',
    ],
    'travamento': [
        'Tá repetindo o último segundo e não sai disso',
        'Ficou congelado no pé da jogadora antes do passe',
        'A live para toda vez que começa a jogada',
        'Só vejo o círculo girando e nada de jogo',
        'O vídeo anda um pouquinho e fica estático de novo',
        'Precisei recarregar porque o player não avançava',
        'A transmissão fechou e abriu sozinha pela terceira vez',
        'Aqui a reprodução fica dando pausa sem eu tocar',
        'Desde o lateral a imagem não se mexe',
        'A live não sai da tela de carregamento',
        'Tá impossível acompanhar com essas pausas no player',
        'Perdi a jogada porque o vídeo ficou preso de novo',
    ],
    'sincronizacao': [
        'A jogadora já cabeceou e só agora veio o som da bola',
        'O repórter abre a boca bem depois de sair a voz',
        'A locução tá narrando uma jogada que ainda nem apareceu',
        'Ouvi a comemoração e a bola ainda tava no meio de campo',
        'A fala da entrevista não acompanha o movimento da boca',
        'O barulho da trave chega antes do chute aparecer',
        'O som da live tá uns segundos atrás da imagem',
        'A narradora tá adiantando tudo que vou ver na tela',
        'O vídeo mostra a cobrança mas o áudio ainda tá no lance anterior',
        'A reação da arquibancada só chega depois do replay',
        'Tem uma diferença de tempo entre o que escuto e o que vejo',
        'Os lábios da comentarista não combinam com a fala que chega',
    ],
    'feedback_transmissao': [
        'A narradora de hoje transmite muita emoção',
        'Curti demais o jeito que explicaram a formação',
        'Essa equipe de reportagem conhece muito do assunto',
        'Achei exagerada a quantidade de piadas na cabine',
        'O pessoal da transmissão tá de parabéns pelo pré-jogo',
        'A voz da narradora tá limpa demais hoje, muito bom',
        'Que qualidade de imagem maravilhosa nessa live',
        'O comentarista se perdeu na explicação da jogada kkk',
        'Não gostei de como a produção cortou pra entrevista',
        'A escolha dos convidados foi muito boa',
        'Gostei do equilíbrio entre análise e resenha na cabine',
        'Podiam falar menos de assuntos fora do jogo na narração',
    ],
    'reacao_partida': [
        'Essa ponta tá dando trabalho pra lateral',
        'A goleira ficou parada feito estátua no chute',
        'O ataque não consegue passar dessa marcação',
        'Essa defesa tá muito desorganizada hoje',
        'O passe saiu na medida certa pra camisa nove',
        'Que falta boba perto da área',
        'A atacante demorou demais pra bater',
        'O meio de campo ficou sem sintonia nessa jogada',
        'A capitã chamou a responsabilidade agora',
        'A torcida adversária ficou muda com essa jogada',
        'A zagueira salvou em cima da linha',
        'O time tá engasgando na saída de bola',
    ],
    'oportunidade_conteudo': [
        'Recortem essa defesa pra colocar no Instagram depois',
        'Quero um vídeo dos bastidores dessa preparação',
        'Podia rolar um compilado dos passes da camisa oito',
        'Essa entrevista merece virar um short',
        'Façam um especial sobre as goleiras do torneio',
        'Posta essa análise tática separada da live',
        'Queria ver os melhores dribles num vídeo só',
        'A conversa sobre a base dava um episódio inteiro',
        'Mostrem os bastidores da cabine num conteúdo depois',
        'Pega a reação das reservas pra fazer um corte',
        'Podiam publicar os lances desse primeiro tempo',
        'Faz um vídeo contando a trajetória dessa atacante',
    ],
    'outros': [
        'Cheguei agora depois da faculdade',
        'Abraço pra quem tá vendo do interior',
        'Vou pegar água e já volto aqui',
        'Alguém mais assistindo na TV da sala?',
        'Boa live pra todo mundo do chat',
        'Meu cachorro não sai da frente da TV',
        'Hoje tô acompanhando de casa com a família',
        'Alguém sabe o nome da cidade onde mora a galera do chat?',
        'Salve pra quem chegou cedo',
        'Vou fazer um lanche rapidinho',
        'Amanhã tenho aula cedo pessoal',
        'Minha internet é nova, instalei ontem',
    ],
}
GOAL_TEXTS = [
    'GOOOOOOOL QUE JOGADA',
    'É REDE MINHA GENTE',
    'QUE GOL DA CAMISA DEZ',
    'EU SABIA QUE IA SAIR ESSE GOL',
    'VAMO QUE VAMO BRASIL',
    'A GOLEIRA NEM VIU A BOLA PASSAR',
    'QUE BATIDA NO CANTINHO',
    'A ARQUIBANCADA VEIO ABAIXO AGORA',
    'GOLAÇO DE FORA DA ÁREA',
    'ESSA JOGADORA É CRAQUE DEMAIS',
    'NÃO ACREDITO NESSE GOL',
    'O ESTÁDIO EXPLODIU COM ESSA FINALIZAÇÃO',
]

INCIDENTS = [
    ('INC01', 'problema_audio', 12, 15, 20),
    ('INC02', 'problema_video', 17, 19, 16),
    ('INC03', 'travamento', 21, 23, 24),
    ('INC04', 'sincronizacao', 25, 27, 12),
]
ISOLATED = {3: 'problema_audio', 10: 'travamento', 20: 'sincronizacao'}
NORMAL_CATEGORIES = ['reacao_partida', 'feedback_transmissao', 'oportunidade_conteudo', 'outros']


def normalized(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


def timestamp(minute, second=0):
    return (START + timedelta(minutes=minute, seconds=second)).isoformat()


def generate():
    rng = random.Random(SEED)
    SYNTHETIC.mkdir(parents=True, exist_ok=True)
    evaluation = pd.read_csv(SYNTHETIC / 'classification_test.csv', dtype=str, keep_default_na=False)
    known = {normalized(text) for text in evaluation['message']}
    all_texts = [text for pool in TEXTS.values() for text in pool] + GOAL_TEXTS
    normalized_texts = [normalized(text) for text in all_texts]
    if len(set(normalized_texts)) != len(normalized_texts):
        raise ValueError('Existem textos repetidos no repertório da simulação.')
    if known.intersection(normalized_texts):
        raise ValueError('Existem textos da avaliação original no repertório da simulação.')

    messages, labels, scenarios = [], [], []
    for minute in range(30):
        goal = 6 <= minute < 10
        total = 110 if goal else 60
        incident = next((item for item in INCIDENTS if item[2] <= minute < item[3]), None)
        category = incident[1] if incident else ISOLATED.get(minute)
        technical_count = incident[4] if incident else int(category is not None)
        window = []
        for _ in range(technical_count):
            window.append((rng.choice(TEXTS[category]), category))
        for _ in range(total - technical_count):
            if goal and rng.random() < 0.80:
                window.append((rng.choice(GOAL_TEXTS), 'reacao_partida'))
            else:
                cat = rng.choices(NORMAL_CATEGORIES, weights=[65, 18, 7, 10], k=1)[0]
                window.append((rng.choice(TEXTS[cat]), cat))
        rng.shuffle(window)
        
        for j, (text, cat) in enumerate(window):
            message_id = f'SIM{len(messages) + 1:04d}'
            messages.append({'message_id': message_id, 'video_id': VIDEO_ID,
                             'published_at': timestamp(minute, j * 60 / total), 'message': text})
            labels.append({'message_id': message_id, 'expected_category': cat})
        scenarios.append({'minute': minute, 'window_start': timestamp(minute),
                          'scenario': category if incident else 'gol' if goal else 'relato_isolado' if category else 'normal',
                          'expected_active_category': category if incident else '',
                          'expected_technical_messages': technical_count,
                          'total_messages': total})

    df = pd.DataFrame(messages)
    truth = pd.DataFrame(labels)
    incidents = pd.DataFrame([{'incident_id': i, 'category': c, 'start_at': timestamp(a),
                               'end_at': timestamp(b)} for i, c, a, b, _ in INCIDENTS])
    assert len(df) == 2000 and df['message_id'].is_unique
    assert len(truth) == len(df)
    assert not df.isna().any().any()
    assert pd.to_datetime(df['published_at'], format='ISO8601', utc=True).is_monotonic_increasing
    for name, table in [('broadcast_simulation.csv', df), ('simulation_ground_truth.csv', truth),
                        ('simulation_incidents.csv', incidents), ('simulation_scenarios.csv', pd.DataFrame(scenarios))]:
        table.to_csv(SYNTHETIC / name, index=False, encoding='utf-8-sig')
    print('Simulação gerada com sucesso!')
    print(f'Mensagens: {len(df)} | Textos distintos: {df["message"].nunique()}')
    print(f'Duração simulada: 30 minutos | Incidentes planejados: {len(incidents)}')
    print(f'Relatos técnicos planejados: {truth["expected_category"].isin([i[1] for i in INCIDENTS]).sum()}')
    print(f'Sobreposição textual exata com a base de avaliação: 0')
    print(f'Arquivos salvos em: {SYNTHETIC}')


def classify():
    from classifier import classificar_lote, BATCH_SIZE, MODEL

    df = pd.read_csv(SYNTHETIC / 'broadcast_simulation.csv', dtype=str, keep_default_na=False)
    if not df['video_id'].eq(VIDEO_ID).all():
        raise ValueError('A classificação é exclusiva para a transmissão sintética.')
    if not df['message_id'].is_unique or df['message'].str.strip().eq('').any():
        raise ValueError('A base tem IDs duplicados ou mensagens vazias.')
    unique = df[['message']].drop_duplicates().reset_index(drop=True)
    unique['message_id'] = [f'TXT{i+1:04d}' for i in range(len(unique))]
    PROCESSED.mkdir(parents=True, exist_ok=True)
    results, elapsed = [], 0.0
    print(f'Modelo: {MODEL} | Textos distintos: {len(unique)} | Mensagens: {len(df)}')
    for start in range(0, len(unique), BATCH_SIZE):
        batch = unique.iloc[start:start + BATCH_SIZE]
        classified, seconds = classificar_lote(batch)
        results.extend(classified)
        elapsed += seconds
        print(f'Textos classificados: {len(results)}/{len(unique)} | Tempo do lote: {seconds:.2f}s')
    predictions = unique.merge(pd.DataFrame(results), on='message_id', validate='one_to_one')
    if len(predictions) != len(unique):
        raise ValueError('Nem todos os textos foram classificados.')
    final = df.merge(predictions[['message', 'predicted_category', 'sentiment']], on='message', validate='many_to_one')
    if len(final) != len(df):
        raise ValueError('Nem todas as mensagens receberam classificação.')
    final.to_csv(PROCESSED / 'broadcast_classified.csv', index=False, encoding='utf-8-sig')
    print(f'Classificação concluída: {len(final)} mensagens | {len(unique)} textos distintos')
    print(f'Tempo total das requisições: {elapsed:.2f}s')
    print(f'Arquivo salvo em: {PROCESSED / "broadcast_classified.csv"}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--classificar', action='store_true')
    args = parser.parse_args()
    if args.classificar:
        classify()
    else:
        generate()
