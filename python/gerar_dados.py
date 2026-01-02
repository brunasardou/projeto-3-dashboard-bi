# gerar_dados.py
# Projeto 3 — Dataset simulado para BI (modelo estrela)
# Saída: /data/*.csv

from __future__ import annotations
import os
import random
from datetime import date, datetime, timedelta

import pandas as pd


# =========================
# CONFIG
# =========================
SEED = 42
random.seed(SEED)

OUT_DIR = "data"

# Tamanhos do dataset (ajuste como quiser)
N_CLIENTES = 1200
N_PROFISSIONAIS = 65
N_SERVICOS = 18
N_ATENDIMENTOS = 45000  # bom pra dashboard ficar "pesado o suficiente"
MESES_BACK = 12         # últimos 12 meses

# Proporções / regras de negócio simuladas
P_CANCELADO = 0.13  # taxa de cancelamento ~13%
P_REAGENDADO_DENTRO_7D = 0.35  # chance do cliente voltar rápido após cancelamento (efeito funil)
P_SATISFACAO_PREENCHIDA = 0.78  # nem todo mundo avalia

# =========================
# HELPERS
# =========================
def ensure_out_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)

def pick_weighted(items, weights):
    return random.choices(items, weights=weights, k=1)[0]

def daterange(start: date, end: date):
    cur = start
    while cur <= end:
        yield cur
        cur += timedelta(days=1)

def to_iso(d: date) -> str:
    return d.strftime("%Y-%m-%d")

def clamp(x, lo, hi):
    return max(lo, min(hi, x))

# =========================
# DIM: DATAS
# =========================
def build_dim_datas(start_d: date, end_d: date) -> pd.DataFrame:
    rows = []
    for d in daterange(start_d, end_d):
        rows.append({
            "data": to_iso(d),
            "ano": d.year,
            "mes": d.month,
            "nome_mes": d.strftime("%B"),
            "trimestre": f"Q{((d.month - 1)//3)+1}",
            "dia": d.day,
            "dia_semana": d.strftime("%A"),
            "is_fim_semana": 1 if d.weekday() >= 5 else 0
        })
    return pd.DataFrame(rows)

# =========================
# DIM: CLIENTES
# =========================
def build_dim_clientes(n: int) -> pd.DataFrame:
    # Lista curta de cidades/UF (suficiente pra análises no mapa e segmentação)
    locais = [
        ("São Paulo", "SP"), ("Rio de Janeiro", "RJ"), ("Belo Horizonte", "MG"),
        ("Curitiba", "PR"), ("Porto Alegre", "RS"), ("Salvador", "BA"),
        ("Brasília", "DF"), ("Recife", "PE"), ("Fortaleza", "CE"),
        ("Campinas", "SP"), ("Niterói", "RJ"), ("Santos", "SP"),
        ("Goiânia", "GO"), ("Florianópolis", "SC"), ("Vitória", "ES"),
    ]
    nomes = [
        "Ana", "Bruno", "Carla", "Daniel", "Eduarda", "Felipe", "Gabriela", "Henrique",
        "Isabela", "João", "Larissa", "Marcos", "Natália", "Otávio", "Patrícia", "Rafael",
        "Sofia", "Thiago", "Vanessa", "Yasmin", "Camila", "Pedro", "Beatriz", "Lucas",
        "Mariana", "Gustavo", "Letícia", "Diego", "Juliana", "Matheus"
    ]
    sobrenomes = [
        "Silva", "Souza", "Santos", "Oliveira", "Pereira", "Lima", "Carvalho", "Gomes",
        "Ribeiro", "Almeida", "Costa", "Fernandes", "Rocha", "Martins", "Araújo", "Barbosa"
    ]
    sexos = ["F", "M"]
    # distribuição simples de idade (mais adultos)
    def gerar_idade():
        base = int(random.gauss(36, 12))
        return clamp(base, 16, 85)

    rows = []
    for i in range(1, n + 1):
        cidade, estado = random.choice(locais)
        nome = f"{random.choice(nomes)} {random.choice(sobrenomes)}"
        sexo = random.choice(sexos)
        idade = gerar_idade()
        rows.append({
            "cliente_id": i,
            "nome_cliente": nome,
            "sexo": sexo,
            "idade": idade,
            "cidade": cidade,
            "estado": estado
        })
    return pd.DataFrame(rows)

# =========================
# DIM: PROFISSIONAIS
# =========================
def build_dim_profissionais(n: int) -> pd.DataFrame:
    nomes = [
        "Aline", "Bruno", "Caio", "Débora", "Eduardo", "Fernanda", "Guilherme", "Helena",
        "Igor", "Jéssica", "Karen", "Leandro", "Melissa", "Nicolas", "Paula", "Renato",
        "Simone", "Tainá", "Ubirajara", "Vitor", "Wesley", "Yuri", "Zuleica"
    ]
    sobrenomes = [
        "Ferreira", "Cardoso", "Moura", "Dias", "Teixeira", "Nogueira", "Pinto", "Campos",
        "Freitas", "Azevedo", "Machado", "Farias", "Mendes"
    ]
    especialidades = [
        "Clínica Geral", "Cardiologia", "Ortopedia", "Pediatria", "Dermatologia",
        "Ginecologia", "Endocrinologia", "Neurologia", "Fisioterapia", "Nutrição"
    ]
    # pesos: mais comum Clínica Geral / Fisio
    espec_weights = [14, 7, 7, 6, 6, 6, 5, 4, 10, 7]
    tipo_contrato = ["CLT", "PJ"]
    contrato_weights = [62, 38]

    rows = []
    for i in range(1, n + 1):
        nome = f"{random.choice(nomes)} {random.choice(sobrenomes)}"
        espec = pick_weighted(especialidades, espec_weights)
        contrato = pick_weighted(tipo_contrato, contrato_weights)
        rows.append({
            "profissional_id": i,
            "nome_profissional": nome,
            "especialidade": espec,
            "tipo_contrato": contrato
        })
    return pd.DataFrame(rows)

# =========================
# DIM: SERVICOS
# =========================
def build_dim_servicos(n: int) -> pd.DataFrame:
    # Catálogo base (se n > len, repete variando nomes)
    base = [
        ("Consulta", "Ambulatorial", 180),
        ("Retorno", "Ambulatorial", 120),
        ("Exame Laboratorial", "Diagnóstico", 90),
        ("Exame de Imagem", "Diagnóstico", 260),
        ("Fisioterapia", "Terapia", 140),
        ("Nutrição", "Terapia", 160),
        ("Procedimento", "Procedimentos", 320),
        ("Check-up", "Pacotes", 550),
        ("Teleconsulta", "Online", 150),
        ("Avaliação", "Ambulatorial", 200),
    ]

    rows = []
    sid = 1
    while sid <= n:
        for (serv, cat, valor) in base:
            if sid > n:
                break
            # pequena variação no preço padrão por “linha de serviço”
            jitter = random.randint(-20, 35)
            rows.append({
                "servico_id": sid,
                "servico": serv if sid <= len(base) else f"{serv} {sid}",
                "categoria": cat,
                "valor_padrao": max(50, valor + jitter)
            })
            sid += 1

    return pd.DataFrame(rows)

# =========================
# FATO: ATENDIMENTOS
# =========================
def build_fato_atendimentos(
    n: int,
    start_d: date,
    end_d: date,
    clientes_df: pd.DataFrame,
    prof_df: pd.DataFrame,
    serv_df: pd.DataFrame
) -> pd.DataFrame:
    cliente_ids = clientes_df["cliente_id"].tolist()
    prof_ids = prof_df["profissional_id"].tolist()
    serv_ids = serv_df["servico_id"].tolist()

    # cria “preferência” de serviços (alguns muito mais frequentes)
    serv_pop = serv_df.copy()
    # pesos por categoria (consulta/ambulatorial + fisio mais frequentes)
    cat_to_weight = {
        "Ambulatorial": 18,
        "Diagnóstico": 10,
        "Terapia": 14,
        "Procedimentos": 7,
        "Pacotes": 4,
        "Online": 6
    }
    serv_weights = [cat_to_weight.get(c, 6) for c in serv_pop["categoria"].tolist()]

    # efeito sazonal simples: mais atendimentos em dias úteis
    def random_date():
        delta = (end_d - start_d).days
        while True:
            d = start_d + timedelta(days=random.randint(0, delta))
            # pondera: fim de semana menos provável
            if d.weekday() < 5:
                return d
            if random.random() < 0.25:
                return d

    # tempo e preço por categoria
    cat_to_time = {
        "Ambulatorial": (15, 40),
        "Diagnóstico": (10, 35),
        "Terapia": (30, 60),
        "Procedimentos": (20, 60),
        "Pacotes": (40, 90),
        "Online": (12, 35)
    }

    # satisfação: melhor quando concluído, pior quando “atrasou muito”
    def gerar_satisfacao(status, tempo, categoria):
        if status != "Concluído":
            return None
        # base por categoria
        base = {
            "Ambulatorial": 4.2,
            "Diagnóstico": 4.0,
            "Terapia": 4.4,
            "Procedimentos": 3.9,
            "Pacotes": 4.1,
            "Online": 4.0
        }.get(categoria, 4.0)

        # penaliza tempos muito altos (simula espera/atendimento longo)
        penal = 0.0
        if tempo > 60:
            penal = 0.5
        elif tempo > 45:
            penal = 0.25

        score = random.gauss(base - penal, 0.55)
        score = clamp(score, 1.0, 5.0)
        # arredonda para 1 casa e converte p/ escala 1..5 inteira (BI fica mais simples)
        return int(round(score))

    rows = []
    atendimento_id = 1

    # Pré-mapeia valores/atributos do serviço para acelerar
    serv_map = serv_df.set_index("servico_id")[["categoria", "valor_padrao"]].to_dict("index")

    for _ in range(n):
        d = random_date()
        cid = random.choice(cliente_ids)
        pid = random.choice(prof_ids)
        sid = pick_weighted(serv_ids, serv_weights)

        cat = serv_map[sid]["categoria"]
        valor_base = serv_map[sid]["valor_padrao"]

        status = "Cancelado" if random.random() < P_CANCELADO else "Concluído"

        # tempo
        tmin, tmax = cat_to_time.get(cat, (15, 45))
        tempo = random.randint(tmin, tmax)

        # valor: variação em torno do padrão (desconto / adicional)
        if status == "Cancelado":
            # alguns cancelamentos geram taxa (no-show)
            valor = 0
            if random.random() < 0.22:
                valor = int(valor_base * random.uniform(0.15, 0.35))
        else:
            mult = random.uniform(0.85, 1.25)
            valor = int(round(valor_base * mult))

        # satisfação (nem todo mundo responde)
        satisf = None
        if status == "Concluído" and random.random() < P_SATISFACAO_PREENCHIDA:
            satisf = gerar_satisfacao(status, tempo, cat)

        rows.append({
            "atendimento_id": atendimento_id,
            "data_atendimento": to_iso(d),
            "cliente_id": cid,
            "profissional_id": pid,
            "servico_id": sid,
            "status": status,
            "valor": valor,
            "tempo_atendimento": tempo,
            "satisfacao": satisf
        })
        atendimento_id += 1

        # Simula re-agendamento rápido pós cancelamento (efeito realista)
        if status == "Cancelado" and random.random() < P_REAGENDADO_DENTRO_7D:
            d2 = d + timedelta(days=random.randint(1, 7))
            if d2 <= end_d:
                sid2 = pick_weighted(serv_ids, serv_weights)
                cat2 = serv_map[sid2]["categoria"]
                valor_base2 = serv_map[sid2]["valor_padrao"]

                status2 = "Concluído" if random.random() < 0.85 else "Cancelado"
                tmin2, tmax2 = cat_to_time.get(cat2, (15, 45))
                tempo2 = random.randint(tmin2, tmax2)

                if status2 == "Cancelado":
                    valor2 = 0
                    if random.random() < 0.18:
                        valor2 = int(valor_base2 * random.uniform(0.15, 0.30))
                    satisf2 = None
                else:
                    valor2 = int(round(valor_base2 * random.uniform(0.85, 1.25)))
                    satisf2 = None
                    if random.random() < P_SATISFACAO_PREENCHIDA:
                        satisf2 = gerar_satisfacao(status2, tempo2, cat2)

                rows.append({
                    "atendimento_id": atendimento_id,
                    "data_atendimento": to_iso(d2),
                    "cliente_id": cid,
                    "profissional_id": pid,
                    "servico_id": sid2,
                    "status": status2,
                    "valor": valor2,
                    "tempo_atendimento": tempo2,
                    "satisfacao": satisf2
                })
                atendimento_id += 1

    df = pd.DataFrame(rows)

    # organiza e cria uma col de mês/ano que ajuda no BI (opcional)
    df["ano_mes"] = df["data_atendimento"].str.slice(0, 7)

    return df

# =========================
# MAIN
# =========================
def main():
    ensure_out_dir(OUT_DIR)

    hoje = date.today()
    start_d = (hoje.replace(day=1) - timedelta(days=MESES_BACK * 31)).replace(day=1)
    end_d = hoje

    # dimensões
    dim_clientes = build_dim_clientes(N_CLIENTES)
    dim_prof = build_dim_profissionais(N_PROFISSIONAIS)
    dim_serv = build_dim_servicos(N_SERVICOS)
    dim_datas = build_dim_datas(start_d, end_d)

    # fato
    fato_atend = build_fato_atendimentos(
        N_ATENDIMENTOS,
        start_d,
        end_d,
        dim_clientes,
        dim_prof,
        dim_serv
    )

    # salva (CSV padrão PT-BR com ;)
    dim_clientes.to_csv(
        os.path.join(OUT_DIR, "clientes.csv"),
        index=False,
        sep=";",
        encoding="utf-8-sig"
    )

    dim_prof.to_csv(
        os.path.join(OUT_DIR, "profissionais.csv"),
        index=False,
        sep=";",
        encoding="utf-8-sig"
    )

    dim_serv.to_csv(
        os.path.join(OUT_DIR, "servicos.csv"),
        index=False,
        sep=";",
        encoding="utf-8-sig"
    )

    dim_datas.to_csv(
        os.path.join(OUT_DIR, "datas.csv"),
        index=False,
        sep=";",
        encoding="utf-8-sig"
    )

    fato_atend.to_csv(
        os.path.join(OUT_DIR, "atendimentos.csv"),
        index=False,
        sep=";",
        encoding="utf-8-sig"
    )

    print("✅ Dataset gerado com sucesso!")
    print(f"- Período: {to_iso(start_d)} até {to_iso(end_d)}")
    print(f"- Clientes: {len(dim_clientes)}")
    print(f"- Profissionais: {len(dim_prof)}")
    print(f"- Serviços: {len(dim_serv)}")
    print(f"- Datas: {len(dim_datas)}")
    print(f"- Atendimentos: {len(fato_atend)}")
    print(f"📁 Arquivos em: ./{OUT_DIR}/")


if __name__ == "__main__":
    main()
