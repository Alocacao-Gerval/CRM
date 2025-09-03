# CRM de Family Office — Cliente 360° (versão Python/Streamlit)
# ------------------------------------------------------------
# Como executar localmente:
# 1) Instale as dependências:  pip install streamlit
# 2) Salve este arquivo como app.py
# 3) Rode:  streamlit run app.py
#
# O app mantém o estado em st.session_state enquanto estiver em execução.
# Suporta: buscar cliente, editar dados, registrar reuniões, estruturas offshore,
# imóveis, carteiras externas, preferências, exportar/importar JSON e "smoke tests".

from __future__ import annotations
import json
import io
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any
from datetime import date, datetime
import streamlit as st

# ----------------------- Modelos / Tipos -----------------------
@dataclass
class PerfilHistorico:
    perfil: str
    data: str  # ISO (YYYY-MM-DD)

@dataclass
class Imovel:
    descricao: str
    localizacao: str = ""
    valorEstimado: str = ""

@dataclass
class Offshore:
    tipo: str  # PIC | Trust | Conta
    jurisdicao: str = ""
    detalhes: str = ""

@dataclass
class CarteiraExterna:
    instituicao: str
    descricao: str = ""

@dataclass
class Reuniao:
    data: str  # ISO (YYYY-MM-DD)
    assunto: str
    resumo: str = ""
    proximosPassos: str = ""

@dataclass
class Cliente:
    id: str
    nome: str = ""
    email: str = ""
    telefone: str = ""
    nascimento: str = ""
    relacionamento: str = "Cliente"
    tags: List[str] = field(default_factory=list)
    pl: str = ""
    perfil: str = "Moderado"
    perfilHistorico: List[PerfilHistorico] = field(default_factory=list)
    ativosPreferidos: List[str] = field(default_factory=list)
    carteirasOutrasInst: List[CarteiraExterna] = field(default_factory=list)
    imoveis: List[Imovel] = field(default_factory=list)
    offshore: List[Offshore] = field(default_factory=list)
    exposicaoExterior: str = ""
    gostos: str = ""
    preferencias: str = ""
    medos: str = ""
    obs: str = ""
    reunioes: List[Reuniao] = field(default_factory=list)
    relacionamentoNotas: List[str] = field(default_factory=list)
    # Preferências adicionais
    preferContact: str | None = None
    periodicidade: str | None = None
    resumoUmaPagina: bool | None = None

# ----------------------- Helpers -----------------------
def avatar_initials(name: str) -> str:
    parts = [p for p in name.strip().split() if p]
    if not parts:
        return "?"
    first = parts[0][0]
    last = parts[-1][0] if len(parts) > 1 else ""
    return (first + last).upper()


def empty_client() -> Cliente:
    # usa timestamp para ID simples
    return Cliente(id=f"c-{int(datetime.now().timestamp()*1000)}")


def build_export_filename(name: str) -> str:
    base = (name or "cliente").strip() or "cliente"
    return f"{base}.json"


def to_dict(obj: Any) -> Any:
    """Converte dataclasses aninhadas em dicts para JSON."""
    if isinstance(obj, list):
        return [to_dict(x) for x in obj]
    if hasattr(obj, "__dataclass_fields__"):
        d = asdict(obj)
        # asdict já converte recursivamente
        return d
    return obj


def from_dict_cliente(data: Dict[str, Any]) -> Cliente:
    # converte dict -> Cliente cuidando das listas tipadas
    return Cliente(
        id=data.get("id", f"c-{int(datetime.now().timestamp()*1000)}"),
        nome=data.get("nome", ""),
        email=data.get("email", ""),
        telefone=data.get("telefone", ""),
        nascimento=data.get("nascimento", ""),
        relacionamento=data.get("relacionamento", "Cliente"),
        tags=list(data.get("tags", [])),
        pl=data.get("pl", ""),
        perfil=data.get("perfil", "Moderado"),
        perfilHistorico=[PerfilHistorico(**ph) for ph in data.get("perfilHistorico", [])],
        ativosPreferidos=list(data.get("ativosPreferidos", [])),
        carteirasOutrasInst=[CarteiraExterna(**ce) for ce in data.get("carteirasOutrasInst", [])],
        imoveis=[Imovel(**im) for im in data.get("imoveis", [])],
        offshore=[Offshore(**o) for o in data.get("offshore", [])],
        exposicaoExterior=data.get("exposicaoExterior", ""),
        gostos=data.get("gostos", ""),
        preferencias=data.get("preferencias", ""),
        medos=data.get("medos", ""),
        obs=data.get("obs", ""),
        reunioes=[Reuniao(**r) for r in data.get("reunioes", [])],
        relacionamentoNotas=list(data.get("relacionamentoNotas", [])),
        preferContact=data.get("preferContact"),
        periodicidade=data.get("periodicidade"),
        resumoUmaPagina=data.get("resumoUmaPagina"),
    )


# ----------------------- Mock Data -----------------------
MOCK_CLIENTES: List[Cliente] = [
    from_dict_cliente({
        "id": "c-ana",
        "nome": "Ana Ribeiro",
        "email": "ana.ribeiro@example.com",
        "telefone": "+55 11 99999-1111",
        "nascimento": "1983-06-12",
        "relacionamento": "Cliente",
        "tags": ["HNW", "Tech Founder"],
        "pl": "R$ 28.5M",
        "perfil": "Arrojado",
        "perfilHistorico": [
            {"perfil": "Moderado", "data": "2021-03-10"},
            {"perfil": "Arrojado", "data": "2023-01-15"},
        ],
        "ativosPreferidos": ["Ações globais", "VC funds", "Cripto (blue chips)"],
        "carteirasOutrasInst": [
            {"instituicao": "Itaú Private", "descricao": "R$ 6.2M em RF e COE"},
            {"instituicao": "BTG Pactual", "descricao": "R$ 4.0M em FIP/FOF"},
        ],
        "imoveis": [
            {"descricao": "Casa em Campos do Jordão", "localizacao": "Campos do Jordão - SP", "valorEstimado": "R$ 5.5M"}
        ],
        "offshore": [
            {"tipo": "PIC", "jurisdicao": "BVI", "detalhes": "Holding de investimentos listados"},
            {"tipo": "Conta", "jurisdicao": "EUA", "detalhes": "Brokerage em NY"},
        ],
        "exposicaoExterior": "~45% do PL em USD",
        "gostos": "Gastronomia, trilhas, arte contemporânea",
        "preferencias": "Relatórios objetivos em 1 página; calls trimestrais",
        "medos": "Volatilidade excessiva e risco de liquidez",
        "obs": "Avaliar consolidação de PIC com trust para sucessão",
        "reunioes": [
            {"data": "2025-08-22", "assunto": "Rebalanceamento trimestral", "resumo": "Reduzir cripto 2pp; aumentar treasuries 10y", "proximosPassos": "Enviar proposta até 26/08"}
        ],
        "relacionamentoNotas": [
            "Gosta de receber relatórios às sextas.",
            "Prefere contato por WhatsApp em horário comercial.",
        ],
    }),
    from_dict_cliente({
        "id": "c-bruno",
        "nome": "Bruno Costa",
        "email": "bruno.costa@example.com",
        "telefone": "+55 21 98888-2222",
        "nascimento": "1976-11-02",
        "relacionamento": "Prospect",
        "tags": ["Empresário", "Imobiliário"],
        "pl": "R$ 12.0M",
        "perfil": "Conservador",
        "perfilHistorico": [{"perfil": "Conservador", "data": "2024-05-02"}],
        "ativosPreferidos": ["CRI/CRA", "Fundos Imobiliários"],
        "carteirasOutrasInst": [],
        "imoveis": [
            {"descricao": "Prédio comercial", "localizacao": "Centro - RJ", "valorEstimado": "R$ 9M"}
        ],
        "offshore": [],
        "exposicaoExterior": "Baixa (<10%)",
        "gostos": "Vela oceânica, vinhos",
        "preferencias": "Reuniões presenciais; aversão a dólar",
        "medos": "Perda permanente de capital",
        "obs": "Tem interesse em planejamento sucessório em 2026",
        "reunioes": [],
        "relacionamentoNotas": ["Indicação do cliente Marcos."],
    }),
]

# ----------------------- Estado -----------------------
if "clientes" not in st.session_state:
    st.session_state.clientes: List[Cliente] = MOCK_CLIENTES.copy()
if "selecionado" not in st.session_state:
    st.session_state.selecionado: str | None = st.session_state.clientes[0].id if st.session_state.clientes else None
if "query" not in st.session_state:
    st.session_state.query = ""

# ----------------------- Funções de Lista / CRUD -----------------------

def get_selected() -> Cliente:
    cid = st.session_state.selecionado
    for c in st.session_state.clientes:
        if c.id == cid:
            return c
    # fallback: cria novo
    nc = empty_client()
    st.session_state.clientes.insert(0, nc)
    st.session_state.selecionado = nc.id
    return nc


def replace_selected(updated: Cliente) -> None:
    for i, c in enumerate(st.session_state.clientes):
        if c.id == updated.id:
            st.session_state.clientes[i] = updated
            return


# ----------------------- UI: Header -----------------------
st.set_page_config(page_title="CRM · Cliente 360°", layout="wide")
st.title("CRM · Cliente 360° (Family Office) — Python/Streamlit")

colA, colB, colC, colD = st.columns([1,1,1,1])
with colA:
    if st.button("Novo Cliente", use_container_width=True):
        nc = empty_client()
        nc.nome = "Novo Cliente"
        st.session_state.clientes.insert(0, nc)
        st.session_state.selecionado = nc.id
with colB:
    # Exportar todos
    _buf = io.StringIO()
    json.dump([to_dict(c) for c in st.session_state.clientes], _buf, ensure_ascii=False, indent=2)
    st.download_button("Exportar todos (JSON)", _buf.getvalue(), file_name="crm-clientes.json", mime="application/json", use_container_width=True)
with colC:
    sel = get_selected()
    _buf1 = io.StringIO()
    json.dump(to_dict(sel), _buf1, ensure_ascii=False, indent=2)
    st.download_button(f"Exportar {sel.nome.split(' ')[0] or 'cliente'} (JSON)", _buf1.getvalue(), file_name=build_export_filename(sel.nome), mime="application/json", use_container_width=True)
with colD:
    up = st.file_uploader("Importar JSON", type=["json"], accept_multiple_files=True)
    if up:
        for f in up:
            try:
                data = json.load(f)
                if isinstance(data, list):
                    for item in data:
                        st.session_state.clientes.append(from_dict_cliente(item))
                elif isinstance(data, dict):
                    st.session_state.clientes.append(from_dict_cliente(data))
            except Exception as e:
                st.warning(f"Arquivo inválido: {f.name} — {e}")

st.divider()

# ----------------------- Sidebar: Busca e Lista -----------------------
colL, colR = st.columns([0.32, 0.68])
with colL:
    st.subheader("Clientes")
    st.session_state.query = st.text_input("Buscar por nome, tag, perfil…", st.session_state.query)

    q = st.session_state.query.strip().lower()
    lista = st.session_state.clientes
    if q:
        def _match(c: Cliente) -> bool:
            hay = " ".join([
                c.nome,
                c.email,
                c.telefone,
                " ".join(c.tags),
                c.perfil,
                c.pl,
            ]).lower()
            return q in hay
        lista = [c for c in lista if _match(c)]

    st.caption(f"{len(lista)} encontrados")
    for c in lista:
        with st.container(border=True):
            cols = st.columns([0.18, 0.82])
            with cols[0]:
                st.markdown(f"**{avatar_initials(c.nome)}**")
            with cols[1]:
                st.markdown(f"**{c.nome or '(sem nome)'}**  ")
                st.caption(f"{c.perfil} · {c.pl or 'PL n/d'}")
                if c.tags:
                    st.markdown(" ".join([f"`{t}`" for t in c.tags]))
            if st.button("Selecionar", key=f"sel-{c.id}"):
                st.session_state.selecionado = c.id

# ----------------------- Main Area: Detalhes do Cliente -----------------------
with colR:
    c = get_selected()
    st.subheader("Visão Geral")
    with st.container(border=True):
        c.nome = st.text_input("Nome", value=c.nome)
        col1, col2, col3 = st.columns(3)
        with col1:
            c.pl = st.text_input("Patrimônio Líquido (PL)", value=c.pl)
        with col2:
            c.perfil = st.selectbox("Perfil de Investimento", ["Conservador", "Moderado", "Arrojado"], index=["Conservador","Moderado","Arrojado"].index(c.perfil) if c.perfil in ["Conservador","Moderado","Arrojado"] else 1)
        with col3:
            c.exposicaoExterior = st.text_input("Exposição ao exterior", value=c.exposicaoExterior)
        col4, col5, col6 = st.columns(3)
        with col4:
            c.email = st.text_input("Email", value=c.email)
        with col5:
            c.telefone = st.text_input("Telefone", value=c.telefone)
        with col6:
            c.nascimento = st.text_input("Data de nascimento (YYYY-MM-DD)", value=c.nascimento)

    st.markdown("### Histórico de Perfil")
    with st.container(border=True):
        addp1, addp2 = st.columns([0.3, 0.7])
        with addp1:
            novo_perfil = st.selectbox("Adicionar perfil", ["Conservador", "Moderado", "Arrojado"], key="novo_perfil")
        with addp2:
            if st.button("Adicionar ao histórico"):
                c.perfilHistorico.append(PerfilHistorico(perfil=novo_perfil, data=date.today().isoformat()))
        if c.perfilHistorico:
            for i, h in enumerate(c.perfilHistorico):
                colx = st.columns([0.3, 0.6, 0.1])
                colx[0].write(h.data)
                colx[1].write(h.perfil)
                if colx[2].button("🗑️", key=f"del-ph-{i}"):
                    c.perfilHistorico.pop(i)

    st.markdown("### Tags e Observações")
    with st.container(border=True):
        new_tag = st.text_input("Adicionar tag", key="new_tag")
        cols = st.columns([0.2, 0.8])
        if cols[0].button("Adicionar") and new_tag.strip():
            c.tags.append(new_tag.strip())
            st.session_state.new_tag = ""
        if c.tags:
            st.write("Tags:", ", ".join([f"`{t}`" for t in c.tags]))
        c.obs = st.text_area("Observações", value=c.obs, height=100)

    st.markdown("### Ativos preferidos")
    with st.container(border=True):
        new_asset = st.text_input("Novo ativo preferido", key="new_asset")
        if st.button("Adicionar ativo") and new_asset.strip():
            c.ativosPreferidos.append(new_asset.strip())
        if c.ativosPreferidos:
            for i, t in enumerate(c.ativosPreferidos):
                cl = st.columns([0.9, 0.1])
                cl[0].write(t)
                if cl[1].button("🗑️", key=f"del-asset-{i}"):
                    c.ativosPreferidos.pop(i)

    st.markdown("### Imóveis")
    with st.container(border=True):
        dsc = st.text_input("Descrição", key="imv-desc")
        loc = st.text_input("Localização", key="imv-loc")
        val = st.text_input("Valor estimado", key="imv-val")
        if st.button("Adicionar imóvel") and dsc.strip():
            c.imoveis.append(Imovel(descricao=dsc.strip(), localizacao=loc.strip(), valorEstimado=val.strip()))
        for i, im in enumerate(c.imoveis):
            colm = st.columns([0.35, 0.35, 0.2, 0.1])
            colm[0].write(im.descricao)
            colm[1].write(im.localizacao)
            colm[2].write(im.valorEstimado)
            if colm[3].button("🗑️", key=f"del-imv-{i}"):
                c.imoveis.pop(i)

    st.markdown("### Estruturas Offshore (PIC, Trust, Conta)")
    with st.container(border=True):
        tipo = st.selectbox("Tipo", ["PIC", "Trust", "Conta"], key="off-tipo")
        jur = st.text_input("Jurisdição", key="off-jur")
        det = st.text_input("Detalhes", key="off-det")
        if st.button("Adicionar estrutura") and (jur.strip() or det.strip()):
            c.offshore.append(Offshore(tipo=tipo, jurisdicao=jur.strip(), detalhes=det.strip()))
        for i, off in enumerate(c.offshore):
            colf = st.columns([0.2, 0.3, 0.4, 0.1])
            colf[0].write(off.tipo)
            colf[1].write(off.jurisdicao)
            colf[2].write(off.detalhes)
            if colf[3].button("🗑️", key=f"del-off-{i}"):
                c.offshore.pop(i)

    st.markdown("### Carteiras em outras instituições")
    with st.container(border=True):
        inst = st.text_input("Instituição", key="ext-inst")
        desc = st.text_input("Descrição", key="ext-desc")
        if st.button("Adicionar carteira") and inst.strip():
            c.carteirasOutrasInst.append(CarteiraExterna(instituicao=inst.strip(), descricao=desc.strip()))
        for i, ce in enumerate(c.carteirasOutrasInst):
            cole = st.columns([0.4, 0.5, 0.1])
            cole[0].write(ce.instituicao)
            cole[1].write(ce.descricao)
            if cole[2].button("🗑️", key=f"del-ext-{i}"):
                c.carteirasOutrasInst.pop(i)

    st.markdown("### Preferências")
    with st.container(border=True):
        colp1, colp2, colp3 = st.columns(3)
        with colp1:
            c.preferContact = st.selectbox("Contato principal", ["Email", "Telefone", "WhatsApp"], index=["Email","Telefone","WhatsApp"].index(c.preferContact) if c.preferContact in ["Email","Telefone","WhatsApp"] else 0)
        with colp2:
            c.periodicidade = st.selectbox("Periodicidade de relatório", ["Mensal", "Bimestral", "Trimestral"], index=["Mensal","Bimestral","Trimestral"].index(c.periodicidade) if c.periodicidade in ["Mensal","Bimestral","Trimestral"] else 2)
        with colp3:
            c.resumoUmaPagina = st.checkbox("Resumo 1 página (sumário executivo)", value=bool(c.resumoUmaPagina))

    st.markdown("### Reuniões e Interações")
    with st.container(border=True):
        rdata = st.text_input("Data (YYYY-MM-DD)", value=date.today().isoformat(), key="mtg-data")
        rassunto = st.text_input("Assunto", key="mtg-assunto")
        rresumo = st.text_area("Resumo", key="mtg-resumo")
        rnext = st.text_area("Próximos passos", key="mtg-next")
        if st.button("Registrar reunião") and rassunto.strip():
            c.reunioes.append(Reuniao(data=rdata.strip(), assunto=rassunto.strip(), resumo=rresumo.strip(), proximosPassos=rnext.strip()))
        if c.reunioes:
            for i, r in enumerate(c.reunioes):
                colr = st.columns([0.15, 0.2, 0.5, 0.15])
                colr[0].write(r.data)
                colr[1].write(r.assunto)
                colr[2].write(r.resumo)
                if colr[3].button("🗑️", key=f"del-mtg-{i}"):
                    c.reunioes.pop(i)

    # Persistir em sessão
    replace_selected(c)

# ----------------------- Smoke Tests -----------------------
def run_smoke_tests() -> list[dict[str, Any]]:
    res: list[dict[str, Any]] = []
    try:
        res.append({"name": "avatar_initials: Ana Ribeiro => AR", "pass": avatar_initials("Ana Ribeiro") == "AR"})
    except Exception as e:
        res.append({"name": "avatar_initials threw", "pass": False, "error": str(e)})
    try:
        ec = empty_client()
        has = all(hasattr(ec, k) for k in ["id", "nome", "perfil", "offshore", "reunioes"])
        res.append({"name": "empty_client shape", "pass": has})
    except Exception as e:
        res.append({"name": "empty_client threw", "pass": False, "error": str(e)})
    try:
        res.append({"name": "build_export_filename default", "pass": build_export_filename("") == "cliente.json"})
        res.append({"name": "build_export_filename name", "pass": build_export_filename("Ana") == "Ana.json"})
    except Exception as e:
        res.append({"name": "build_export_filename threw", "pass": False, "error": str(e)})
    try:
        ok = isinstance(MOCK_CLIENTES, list) and len(MOCK_CLIENTES) >= 2 and all(c.id and c.nome for c in MOCK_CLIENTES)
        res.append({"name": "mock clients basic validity", "pass": ok})
    except Exception as e:
        res.append({"name": "mock clients threw", "pass": False, "error": str(e)})
    return res

st.divider()
st.markdown("#### Testes (dev)")
with st.expander("Mostrar/ocultar resultados de smoke tests"):
    tests = run_smoke_tests()
    for t in tests:
        st.write(f"- {t['name']}: {'✅' if t['pass'] else '❌'}")
        if not t["pass"] and "error" in t:
            st.code(t["error"])
