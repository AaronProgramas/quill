import streamlit as st
import math
import random
from datetime import datetime
from html import escape
import pandas as pd
import numpy as np
from ataques_quill import ataque_armado as aa
from PIL import Image
import folium
from streamlit_folium import st_folium
from branca.element import Template, MacroElement
# ---------------------------
# Configuração da página
# ---------------------------
st.set_page_config(page_title="Ficha Quill", layout="wide")

st.markdown("""
<style>
.big-num{font-size:2.4rem;font-weight:800;line-height:1;margin:.15rem 0 .35rem 0}
.big-num.dmg{color:#22c55e;}  /* verde para Dano */
.pill{display:inline-block;padding:.15rem .55rem;border:1px solid rgba(255,255,255,.18);
      border-radius:999px;margin:.15rem .25rem 0 0;background:rgba(255,255,255,.04)}
.die{display:inline-block;font-weight:700;padding:.15rem .45rem;border-radius:.5rem;
     border:1px dashed rgba(255,255,255,.18);margin:.15rem .2rem 0 0}
.sec-label{opacity:.8;font-size:.9rem;margin-top:.25rem}
</style>
""", unsafe_allow_html=True)


tab1, tab2, tab3, tab4, tab5 = st.tabs(['Ficha', 'Poderes e Talentos', 'Caderno do Alquimista', 'Historia da Personagem', 'Mapa de Arton'])

with tab1:

    def rolar_pericia(nome: str, total: int) -> dict:
        """Rola 1d20 + total para teste de perícia."""
        d20 = random.randint(1, 20)
        return {
            "Habilidade": f"Perícia – {nome}",
            "D20": d20,
    #        "Rolagens": [d20],            # mostra o d20
            "Ataque": d20 + int(total),   # 'show_result' exibe como Ataque/Teste
        }

    def pericias_ui(df):
        col_pericia = "Perícia" if "Perícia" in df.columns else "Pericia"

        # divide o df igualmente em 2 blocos
        n = len(df)
        mid = (n + 1) // 2
        bloco_esq = df.iloc[:mid].reset_index(drop=True)
        bloco_dir = df.iloc[mid:].reset_index(drop=True)

        col_esq, col_dir = st.columns(2, gap="large")

        def render_bloco(container, bloco_df, bloco_tag):
            with container:
                # Cabeçalho visual
                h1, h2, h3 = st.columns([3, 2, 1])
                h1.markdown("**Perícia**")
                h2.markdown("**Atributo**")
                h3.markdown("**Total**")

                # Linhas com botão no Total
                for i, row in bloco_df[[col_pericia, "Atributo", "Total"]].iterrows():
                    c1, c2, c3 = st.columns([3, 2, 1])
                    c1.write(row[col_pericia])
                    c2.write(row["Atributo"])
                    key = f"roll_skill_{bloco_tag}_{i}_{row[col_pericia]}"
                    if c3.button(str(row["Total"]), key=key, use_container_width=True):
                        st.session_state["skill_last_output"] = (
                            f"Perícia: {row[col_pericia]}",
                            rolar_pericia(row[col_pericia], int(row["Total"]))
                        )

        render_bloco(col_esq, bloco_esq, "L")
        render_bloco(col_dir, bloco_dir, "R")

    # ---------------------------
    # Utilitários
    # ---------------------------

    def dado(faces: int, vezes: int = 1) -> list[int]:
        """Rola 'vezes' dados de 'faces' e retorna a lista com os resultados."""
        return [random.randint(1, faces) for _ in range(vezes)]

    def dado_cura_aprimorada(faces: int, vezes: int = 1) -> list[int]:
        return [random.randint(3, faces) for _ in range(vezes)]

    def mod(atr: int) -> int:
        """Modificador de atributo: floor((atributo-10)/2)."""
        return (atr - 10) // 2

    def add_log(msg: str, payload: dict):
        """Salva o resultado no histórico da sessão."""
        if "history" not in st.session_state:
            st.session_state.history = []
        st.session_state.history.insert(0, {"msg": msg, "payload": payload, "ts": datetime.now().strftime("%H:%M:%S")})

    def _pills(items):
        if not items: return ""
        html = "".join(f'<span class="pill">{escape(str(i))}</span>' for i in items)
        return f"<div>{html}</div>"

    def _dice_pills(rolls):
        if not rolls: return ""
        html = "".join(f'<span class="die">{escape(str(r))}</span>' for r in rolls)
        return f"<div>{html}</div>"

    def _find_numeric_by_keywords(data: dict, keywords: tuple[str, ...]):
        """Procura um valor numérico por palavra-chave no nome da chave."""
        for k, v in data.items():
            if isinstance(v, (int, float)):
                kl = k.lower()
                for kw in keywords:
                    if kw in kl:
                        return k, v  # retorna a chave original e o valor
        return None, None

    def show_result(title: str, data: dict):
        """Render amigável: decide o 'Resultado' de forma robusta."""
        # 1) tenta pegar "dano"/"cura" em qualquer variação do nome
        key, val = _find_numeric_by_keywords(data, ("dano", "cura"))

        if key is not None:
            primary_label = "Dano" if "dano" in key.lower() else "Cura"
            primary_value = val
        else:
            # 2) fallback: soma rolagens + mods/bônus numéricos, se existirem
            rolls = data.get("Rolagens") or data.get("rolagens") or []
            total = sum(r for r in rolls if isinstance(r, (int, float)))

            # procura campos numéricos que sejam modificadores/bônus
            bonus = 0
            for k, v in data.items():
                if isinstance(v, (int, float)):
                    kl = k.lower()
                    if "mod" in kl or "bônus" in kl or "bonus" in kl:
                        bonus += v

            if rolls:
                primary_label = "Resultado"
                primary_value = total + bonus
            else:
                # 3) último recurso: mostra ataque/CD ou "-"
                primary_label = "Resultado"
                primary_value = (
                    data.get("Rolagem Acerto")
                    or data.get("Ataque")
                    or data.get("Acerto")
                    or data.get("Rolagem de Ataque")
                    or data.get("CD")
                    or "-"
                )

        alcance = data.get("Alcance") or data.get("alcance")
        efeito  = data.get("Efeito") or data.get("efeito")
        rolls   = data.get("Rolagens") or data.get("rolagens") or []

        with st.container(border=True):
            st.markdown(f"### {title}")
            st.markdown('Alcance: '+(str(alcance)))

            descricao = (
                data.get("Descrição") or data.get("Descricao") or
                data.get("descrição") or data.get("descricao")
            )
            if descricao:
                st.markdown(f"<p style='opacity:.85'>{escape(str(descricao))}</p>", unsafe_allow_html=True)

            left, right = st.columns([2, 1])

            with left:
                st.markdown(f'<div class="sec-label">{escape(primary_label)}</div>', unsafe_allow_html=True)
                num_class = "big-num dmg" if primary_label.lower() == "dano" else "big-num"
                st.markdown(f'<div class="{num_class}">{escape(str(primary_value))}</div>', unsafe_allow_html=True)

                if rolls:
                    st.caption("Rolagens")
                    st.markdown(_dice_pills(rolls), unsafe_allow_html=True)


                chips = []
                #if alcance: chips.append(f"Alcance: {alcance}")
                if efeito:  chips.append(f"Efeito: {efeito}")
                if chips:
                    st.markdown(_pills(chips), unsafe_allow_html=True)

            with right:
                atk_total = data.get("Rolagem de Ataque") or data.get("Ataque") or data.get("Acerto")
                cd_tr     = data.get("CD do TR") or data.get("CD")
                d20       = data.get("D20")

                if atk_total is not None:
                    st.metric("D20/Total", str(d20)+'/'+str(atk_total))
    #                st.markdown(f'<div class="sec-label">{escape('D20')}</div>', unsafe_allow_html=True)
    #                st.markdown(f'<span class="die">{escape(str(d20))}</span></div>', unsafe_allow_html=True)

                if cd_tr is not None:
                    st.metric("CD do TR", cd_tr)

        add_log(title, data)


    def _append_rolagens(res: dict, novas_rols: list[int]):
        if not novas_rols:
            return
        if "Rolagens" in res and isinstance(res["Rolagens"], list):
            res["Rolagens"].extend(novas_rols)
        else:
            res["Rolagens"] = list(novas_rols)

    # ---------------------------
    # FICHA (base do usuário)
    # ---------------------------
    # Ficha
    nivel = 1

    # Atributos
    For = 10
    Des = 22
    Con = 14
    Int = 16
    Sab = 8
    Car = 6

    # Treino perícias (t20)
    if nivel >= 15:
        treino = 6
    elif nivel >= 7:
        treino = 4
    else:
        treino = 2

    # maestria (jjk)
    maestria = math.ceil(1 + nivel/4)

    # calcula valor do atributo
    def mod(atr: int) -> int:
        return (atr - 10) // 2

    # Classe de Armadura
    CA_Natural = 10+mod(Des) 
    Uniforme = 4
    Escudo = 0
    Outros = 0
    CA = (CA_Natural+Uniforme+Escudo+Outros) # mod des n aplicavel
    RD = 0

    # Pontos de Vida - Manual; Pontos de energia =5*nivel+N(mod sab)
    PV = (12+mod(Con))+((nivel-1)*(3+mod(Con)))
    PM = 4*nivel
    PE_maximo_armazenado = 70
    cd_do_tr = 10 + maestria + mod(Int) + 1 # não aplicável

    # ---------------------------
    # Habilidades (coringas)
    # ---------------------------

    venenos = {
        "Nenhum": 0,
        "Veneno de naja": dado(12,1),
        "Veneno de cascavel": dado(12,1)
    }

    # Estilo oculto adiciona o valor tanto em dano quanto na rolagem de ataque

    armas = [
    'Foice com injeção alquímica',
    'Foice',
    'Adaga',
    ]


    cast_arma_escolhida = {
        'Foice com injeção alquímica': aa.foice_alquimica,
        'Foice': aa.foice,
        'Adaga': aa.adaga,
    }

    arma_dano_faces = {
        'Espada Gancho (G 4)': 8,    # no seu código da espada gancho, vi d8
        'Espada Dupla (G 4)': 8,
        'Espada Colossal (G 4)': 12,
        'Nunchako Pesado (G 4)': 6,
        'Lança Grande (G 4)': 10,
        'Machado Grande (G 4)': 12,
        'Foice Grande (G 4) Afiada': 10,
        'Soqueira (G 4)(Aç.B. TP 6m 1PE)': 4,
        'Cardume de Adagas (G 3)': 4,
        'Adaga de Aparar (G 4)': 4,
    }

    def toggle_vantagem(default=False) -> bool:
        return st.checkbox(label='Vantagem',
                        key='vantagem_atual',
                        value=default)
    
    def toggle_duas_armas(default=False) -> bool:
        return st.checkbox(label='Estilo de Duas Armas',
                        key='duas_armas_atual', 
                        value=default)

    def cast_ataque_armado():
        vantagem   = vantagem_atual
        arma       = arma_atual
        veneno     = veneno_atual
        duas_armas = duas_armas_atual

        # --- pega a perícia Luta como a UI de perícias faz ---
        def _luta_total():
            base = mod(Des) + (nivel // 2) + treino
            return base if not duas_armas else base - 2

        luta_total = _luta_total()

        # --- executa a rolagem da ARMA ---
        func = cast_arma_escolhida.get(arma)
        if not func:
            raise ValueError(f"Arma desconhecida: {arma}")
        res = func()  # deve trazer "D20", "Rolagens" e "Dano"

        # --- VANTAGEM: 2d20 pega o maior ---
        d20 = int(res.get("D20") or dado(20, 1)[0])
        if vantagem:
            d20_alt = dado(20, 1)[0]
            d20 = max(d20, d20_alt)
            res["Vantagem (d20)"] = f"{d20} (melhor de 2)"

        # --- TOTAL de ataque (d20 + Luta) ---
        ataque_total = d20 + luta_total
        res["D20"] = d20
        res["Rolagem de Ataque"] = ataque_total
        res["Ataque"] = ataque_total
        res["Bônus Luta (acerto)"] = luta_total

        # --- DANO: +MOD DES ---
        des_bonus = mod(Des)
        res["Dano"] = int(res.get("Dano", 0)) + des_bonus
        res["Bônus Dano (DES)"] = des_bonus

        # --- VENENO: adiciona 1 dado do dicionário 'venenos' ---
        if veneno and veneno != "Nenhum":
            vspec = venenos.get(veneno)
            faces = 12 if not isinstance(vspec, int) else vspec
            rol_ven = dado(faces, 1)
            res["Dano"] += sum(rol_ven)
            _append_rolagens(res, rol_ven)
            res["Veneno"] = veneno
            res["Dados de Veneno"] = f"+1d{faces}"

            # --- descrição extra para 'Veneno de naja' ---
            if veneno == "Veneno de naja":
                rodadas = dado(4, 1)[0]  # mesmo que dado(4)[0]
                desc = (res.get("Descrição") or res.get("Descricao") or "").strip()
                extra = f", aplica veneno por {rodadas} rodadas."
                res["Descrição"] = (desc + extra) if desc else extra

        res["Arma"] = arma
        return res



    def cast_presas_venenosas():
        """Presas Venenosas — adiciona +1d12 de veneno ao dano do Ataque Armado."""
        base = cast_ataque_armado()       # reaproveita todo o fluxo do ataque armado
        extra = dado(12, 1)               # 1d12 adicional
        base["Dano"] = int(base.get("Dano", 0)) + sum(extra)
        _append_rolagens(base, extra)

        # título da ação
        base["Habilidade"] = "Presas Venenosas"

        # descrição visível no card (show_result lê 'Descrição')
        extra_desc = "Poder concedido por Sszzaas: Adiciona mais 1d12 de veneno à rolagem de dano"
        base["Descrição"] = (extra_desc)

        # opcional: também manter em 'Descrição Extra'
        base["Descrição Extra"] = extra_desc

        return base

    def cast_dano_latente():
        return {
        "Habilidade": 'Veneno - Dano Latente',
        "Alcance": "-",
        "Descrição": "O veneno ainda corre nas veias do alvo.",
        "Dano": dado(12)[0],        
        }


    # ---------------------------
    # LAYOUT
    # ---------------------------


    # ----- Colunas principais
    col_ficha, col_pericias, col_habs = st.columns([2, 3, 2], gap="large")

    st.sidebar.title('Quill')
    st.sidebar.image('quill.png')
#    st.sidebar.markdown('---')
    st.sidebar.subheader('Quem é ela?')
    st.sidebar.write('Quill é uma inventora que acaba de sair de Lamnor para sobreviver na civilização')

    def escolher_veneno(estilo_oculto: list) -> str:
        return st.selectbox(label='Veneno', options=estilo_oculto, key='veneno_selecionado')

    def escolher_arma(armas: list) -> str:
        return st.selectbox(label='Armas', options=armas, key='arma_selecionada')

    emoji_ataque_armado = {
        'Foice com injeção alquímica': '𓌳',
        'Foice': '𓌳',
        'Adaga': '🗡',
    }

    def select_ca_outros(default: int = 0, min_value: int = -50, max_value: int = 50) -> int:
        # usa o último valor salvo como default nos reruns
        val = int(st.session_state.get('ca_outros_atual', default))
        return st.number_input(
            label='Modificadores de CA extra',
            value=val,
            step=1,
            min_value=min_value,
            max_value=max_value,
            key='ca_outros_atual',
            format="%d",
        )

    def select_rd_outros(default: int = 0, min_value: int = -50, max_value: int = 50) -> int:
        # usa o último valor salvo como default nos reruns
        val = int(st.session_state.get('rd_outros_atual', default))
        return st.number_input(
            label='Modificadores de RD extra',
            value=val,
            step=1,
            min_value=min_value,
            max_value=max_value,
            key='rd_outros_atual',
            format="%d",
        )

    with col_pericias:
        per1, per2, per3 = st.columns([3,2,2])
        with per1:
    #        st.subheader('Perícias')
            st.subheader("Perícias (Treino: "+ str(treino)+')')

        with per2:
            ca_outros_atual = select_ca_outros(default=0)
            #kukan_no_kyoka_atual = escolher_kukan_no_kyoka(kukan)
        with per3:
            rd_outros_atual = select_rd_outros(default=0)

    with col_habs:
        a1, a2, a3 = st.columns([4,2,3])
        with a1:
            st.subheader("Armas/Venenos")
        with a2:
            vantagem_atual = toggle_vantagem(default=False)
        with a3:
            duas_armas_atual = toggle_duas_armas(default=False)
        # Botoes e os krl
        b1, b2 = st.columns(2)
        with b1:
            arma_atual = escolher_arma(armas)
        with b2:
            veneno_atual = escolher_veneno(venenos)
        b21, b22 = st.columns(2)
        
        st.subheader('Habilidades')

        # --- botões (apenas definem o 'clicked')
        c1, c2 = st.columns(2)
        c3, c4 = st.columns(2)

        clicked = None
        if c1.button(emoji_ataque_armado.get(arma_atual)+" Ataque Armado", use_container_width=True):
            clicked = ("Ataque Armado", cast_ataque_armado())
        if c2.button("☣︎ Presas Venenosas", use_container_width=True):
            clicked = ("Presas Venenosas", cast_presas_venenosas())
        if c3.button("☣︎ Veneno - Dano Latente", use_container_width=True):
            clicked = ("Veneno - Dano Latente", cast_dano_latente())
        # salva o último output clicado
        if clicked:
            st.session_state["last_output"] = clicked

        # --- render fixo do output (sempre abaixo do '---')
        if "last_output" in st.session_state:
            title, payload = st.session_state["last_output"]
            show_result(title, payload)
        else:
            st.caption("Clique numa habilidade para rolar.")

        st.markdown("---")

        st.subheader("Perícias")
        # Resultado fixo acima da tabela
        if "skill_last_output" in st.session_state:
            title, payload = st.session_state["skill_last_output"]
            show_result(title, payload)
        else:
            st.caption("Clique no valor Total para rolar a perícia.")


    #def modificadores_ca(modificador_ca) -> int:
    #def mod_ca_golpe_descendente() -> int:
    #    if golpe_descendente_atual is True:
    #        return maestria
    #    else:
    #        return 0
        
    def mod_ca_postura() -> int:
        if postura_atual == 'Postura do Sol':
            return -4
        else:
            return 0
        
    modificadores_ca = ca_outros_atual

    #def mod_rd_adagas() -> int:
    #    if arma_atual == 'Cardume de Adagas (G 3)':
    #        return 4*maestria
    #    elif arma_atual == 'Adaga de Aparar (G 4)':
    #        return 4*maestria
    #    else:
    #        return 0
        
    #def mod_rd_guarda() -> int:
    #    if guarda_atual is True:
    #        return acerto_armas.get(arma_atual) + (nivel//2) + adicional_kukan.get(kukan_no_kyoka_atual)
    #    else:
    #        return 0

    modificadores_rd = rd_outros_atual
    # ----- Coluna Ficha (sidebar visual)
    with col_ficha:
        st.subheader("📜 Ficha da Personagem")
        with st.container(border=True):
            st.markdown("#### Nível e Recursos")
            c1, c2 = st.columns(2)
            c1.metric("Nível", nivel)
            c2.metric("CA Base/CA Atual", str(CA)+'/'+str(CA+modificadores_ca))
            c1.metric("PV/RD", str(PV)+'/'+str(RD+modificadores_rd))
            c2.metric("PM", PM)
    #        c3.metric("PE Maximo (Armazenado)", PE_maximo_armazenado)

            # estado inicial (iguais ao máximo)
            if "pv_atual" not in st.session_state:
                st.session_state.pv_atual = PV
            if "pe_atual" not in st.session_state:
                st.session_state.pe_atual = PM

            # uma única linha com inputs, alinhados com PV/PE
            c1.number_input("PV atual", min_value=-PV//2, step=1, key="pv_atual")
            c2.number_input("PE atual", min_value=0, step=1, key="pe_atual")
    #        c3.number_input("PE Armazenado Atual", min_value=0, max_value=PE_maximo_armazenado, step=1, key="pe_armazenado_atual")


            st.markdown("---")
            st.markdown("#### Atributos")
            a1, a2 = st.columns(2)
            a1.write(f"**For**: {For} ({mod(For):+d})")
            a1.write(f"**Des**: {Des} ({mod(Des):+d})")
            a1.write(f"**Con**: {Con} ({mod(Con):+d})")
            a2.write(f"**Int**: {Int} ({mod(Int):+d})")
            a2.write(f"**Sab**: {Sab} ({mod(Sab):+d})")
            a2.write(f"**Car**: {Car} ({mod(Car):+d})")
        st.markdown("### 🧾 Histórico")
        
        if "history" in st.session_state and st.session_state.history:
            for item in st.session_state.history[:10]:
                with st.expander(f"[{item['ts']}] {item['msg']}", expanded=False):
                    st.json(item["payload"], expanded=False)
        else:
            st.caption("Sem rolagens ainda. Lance uma habilidade!")



    # Perícias - ETL
    df = pd.read_csv('pericias.csv')



    # Perícias com Maestria
    per_treinadas = ['Diplomacia', 'Iniciativa', 'Luta', 'Ofício (Alquimia)', 'Ofício (Armeiro)', 'Vontade']
    per_outros2 = 2
    per_com_outros2 = ['Ofício (Alquimia)']
    per_outrosmenos5 = -5
    per_com_outrosmenos5 = ['Vontade']

    #st.sidebar.subheader('Debugging')
    #st.sidebar.write(per_kukan)

    # 1) mapa tolerante de rótulos de atributo -> modificador
    attr_mod_map = {
        "for": mod(For), "força": mod(For), "forca": mod(For), "str": mod(For),
        "des": mod(Des), "dex": mod(Des), "destreza": mod(Des),
        "con": mod(Con), "constituição": mod(Con), "constituicao": mod(Con),
        "int": mod(Int), "inteligência": mod(Int), "inteligencia": mod(Int),
        "sab": mod(Sab), "sabedoria": mod(Sab),
        "car": mod(Car), "carisma": mod(Car),
    }

    # 2) normaliza nomes de colunas (com ou sem acento)
    col_pericia = "Pericia" if "Pericia" in df.columns else "Pericia"

    # 3) componentes
    df["ModAtrib"] = df["Atributo"].map(lambda s: attr_mod_map.get(str(s).strip().lower(), 0))
    df["LvlHalf"]  = nivel // 2
    df["Treino"] = np.where(df[col_pericia].isin(per_treinadas), treino, 0)
    df["Outros2"]   = np.where(df[col_pericia].isin(per_com_outros2), per_outros2, 0)
    df["Outrosmenos5"]   = np.where(df[col_pericia].isin(per_com_outrosmenos5), per_outrosmenos5, 0)


    # 4) total final
    df["Total"] = df["ModAtrib"] + df["LvlHalf"] + df["Treino"] + df["Outros2"] + df["Outrosmenos5"]


    # ----- Col Pericias
    with col_pericias:
        pericias_ui(df)

with tab2:
    st.markdown("""
    <style>
    .habilidade-card {
        background: rgba(255,255,255,.03);
        border: 1px solid rgba(255,255,255,.12);
        border-radius: 12px;
        padding: 1.2rem 1.4rem;
        margin-bottom: 1.2rem;
    }
    .habilidade-titulo {
        color: #ff5555;
        font-weight: 800;
        font-size: 1.2rem;
        margin-bottom: 0.2rem;
    }
    .habilidade-sub {
        font-size: 0.9rem;
        opacity: 0.75;
        margin-bottom: 0.7rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
    }
    .habilidade-texto {
        text-align: justify;
        line-height: 1.7;
    }
    </style>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2, gap="large")

    # --- COLUNA 1 ---
    with col1:
        with st.container(border=False):
            st.markdown("""
            <div class="habilidade-card">
              <div class="habilidade-titulo">Sortudo</div>
              <div class="habilidade-texto">
                Você pode gastar <strong>3 PM</strong> para rolar novamente um teste recém realizado 
                <em>(apenas uma vez por teste)</em>.
              </div>
            </div>
            """, unsafe_allow_html=True)

        with st.container(border=False):
            st.markdown("""
            <div class="habilidade-card">
              <div class="habilidade-titulo">Presas Venenosas</div>
              <div class="habilidade-sub">Sszzaas</div>
              <div class="habilidade-texto">
                Você pode gastar uma <strong>ação de movimento</strong> e <strong>1 PM</strong> para envenenar uma arma corpo a corpo
                que esteja empunhando. Em caso de acerto, a arma causa <strong>1d12 pontos de dano de veneno</strong>.
                A arma permanece envenenada até atingir uma criatura ou até o fim da cena,
                o que acontecer primeiro.
              </div>
            </div>
            """, unsafe_allow_html=True)

        with st.container(border=False):
            st.markdown("""
            <div class="habilidade-card">
            <div class="habilidade-titulo">Tolo</div>
            <div class="habilidade-texto">
                É fácil enganá-lo.<br><br>
                <strong>Efeito:</strong> você sofre <strong>–5</strong> em testes de <strong>Vontade</strong>.
            </div>
            </div>
            """, unsafe_allow_html=True)

    # --- COLUNA 2 ---
    with col2:
        with st.container(border=False):
            st.markdown("""
            <div class="habilidade-card">
              <div class="habilidade-titulo">Acuidade com Arma</div>
              <div class="habilidade-texto">
                Quando usa uma <strong>arma leve de corpo a corpo</strong> ou uma <strong>arma de arremesso</strong>,
                você pode usar seu <strong>modificador de Destreza</strong> em vez de Força nos testes de ataque
                e rolagens de dano.
                <br><em>Pré-requisito: Des 13.</em>
              </div>
            </div>
            """, unsafe_allow_html=True)

        with st.container(border=False):
            st.markdown("""
            <div class="habilidade-card">
              <div class="habilidade-titulo">Estilo de Duas Armas</div>
              <div class="habilidade-texto">
                Se estiver usando <strong>duas armas</strong> (e pelo menos uma delas for leve)
                e fizer a ação atacar, você pode fazer <strong>dois ataques</strong>, um com cada arma.
                Se fizer isso, sofre <strong>–2 em todos os testes de ataque</strong> até o seu próximo turno.
                <br><br>
                Se você possuir <strong>Ambidestria</strong>, não sofre essa penalidade.
                <br><em>Pré-requisito: Des 15, treinado em Luta.</em>
              </div>
            </div>
            """, unsafe_allow_html=True)

with tab3:
    # ======= TEMA / ESTILO (apenas visual) =======
    st.markdown("""
        <style>
        .snake-title {font-size:1.4rem; font-weight:700; letter-spacing:.5px}
        .chip {display:inline-block; padding:4px 10px; border-radius:999px; border:1px solid #1e2b28; margin:0 6px 6px 0; font-size:.85rem}
        .chip-Contato   {background:rgba(0,255,170,.08)}
        .chip-Ferimento {background:rgba(0,196,255,.08)}
        .chip-Inalação  {background:rgba(187,128,255,.10)}
        .chip-Ingestão  {background:rgba(255,200,120,.10)}
        </style>
    """, unsafe_allow_html=True)

    st.markdown('<div class="snake-title">🧪 Venenos</div>', unsafe_allow_html=True)

    # ======= BASE =======
    venenos_rows = [
        {"Veneno": "Bile de dragão",         "Tipo": "Contato",   "CD": 25, "Efeito": "Vítima fica debilitada (fraca).",                                                        "Preço": "T$ 1.000"},
        {"Veneno": "Extrato de lótus negra", "Tipo": "Contato",   "CD": 25, "Efeito": "Vítima cai com −1 PV (10d6 de dano).",                                                    "Preço": "T$ 3.000"},
        {"Veneno": "Pomada bege",            "Tipo": "Contato",   "CD": 20, "Efeito": "Vítima fica imóvel (lenta) por 1d6 rodadas.",                                             "Preço": "T$ 600"},
        {"Veneno": "Essência de sombra",     "Tipo": "Ferimento", "CD": 20, "Efeito": "Vítima fica fraca.",                                                                      "Preço": "T$ 50"},
        {"Veneno": "Peçonha cegante",        "Tipo": "Ferimento", "CD": 20, "Efeito": "Vítima fica cega (ofuscada).",                                                            "Preço": "T$ 600"},
        {"Veneno": "Raiz paralisante",       "Tipo": "Ferimento", "CD": 20, "Efeito": "Vítima fica paralisada (lenta) por 1d6 rodadas.",                                         "Preço": "T$ 1.000"},
        {"Veneno": "Veneno de cascavel",     "Tipo": "Ferimento", "CD": 15, "Efeito": "1d12 de dano (metade do dano).",                                                          "Preço": "T$ 50"},
        {"Veneno": "Veneno de naja",         "Tipo": "Ferimento", "CD": 15, "Efeito": "1d12 de dano por rodada durante 1d4 rodadas (metade do dano).",                           "Preço": "T$ 100"},
        {"Veneno": "Gás da sonolência",      "Tipo": "Inalação",  "CD": 25, "Efeito": "Vítima fica inconsciente (enjoada por 1 rodada).",                                        "Preço": "T$ 1.000"},
        {"Veneno": "Névoa da insanidade",    "Tipo": "Inalação",  "CD": 25, "Efeito": "Vítima fica confusa.",                                                                     "Preço": "T$ 600"},
        {"Veneno": "Arsênico",               "Tipo": "Ingestão",  "CD": 15, "Efeito": "1d12 de dano por rodada durante 1d4 rodadas.",                                            "Preço": "T$ 100"},
        {"Veneno": "Pó de lich",             "Tipo": "Ingestão",  "CD": 25, "Efeito": "1d12 de dano por rodada durante 2d4 rodadas.",                                            "Preço": "T$ 3.000"},
        {"Veneno": "Sonífero",               "Tipo": "Ingestão",  "CD": 20, "Efeito": "Vítima fica inconsciente (enjoada por 1 rodada).",                                        "Preço": "T$ 300"},
    ]
    df_ven = pd.DataFrame(venenos_rows)

    # campo auxiliar para ordenação por preço
    def _preco_to_num(p: str) -> int:
        return int(p.replace("T$", "").replace(".", "").replace(" ", ""))
    df_ven["Preço_num"] = df_ven["Preço"].apply(_preco_to_num)

    # ======= FILTROS LEVES (apenas navegação/visual) =======
    colA, colB = st.columns([1,7])
    with colA:
        tipos = st.multiselect("Tipo", sorted(df_ven["Tipo"].unique()), [])
        ordem = st.selectbox("Ordenar por", ["Nome (A→Z)", "CD (↑)", "Preço (↑)", "Preço (↓)"])
        cd_min, cd_max = int(df_ven["CD"].min()), int(df_ven["CD"].max())
        faixa_cd = st.slider("CD", cd_min, cd_max, (cd_min, cd_max))
        # ======= CHIPS DE TIPO =======
        st.markdown('<div>', unsafe_allow_html=True)
        for t in sorted(df_ven["Tipo"].unique()):
            st.markdown(f'<span class="chip chip-{t}">{t}</span>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
        
    with colB:
        st.write('')
        vis = df_ven.copy()
        if tipos:
            vis = vis[vis["Tipo"].isin(tipos)]
        vis = vis[(vis["CD"] >= faixa_cd[0]) & (vis["CD"] <= faixa_cd[1])]

        if ordem == "Nome (A→Z)":
            vis = vis.sort_values("Veneno")
        elif ordem == "CD (↑)":
            vis = vis.sort_values("CD")
        elif ordem == "Preço (↑)":
            vis = vis.sort_values("Preço_num")
        elif ordem == "Preço (↓)":
            vis = vis.sort_values("Preço_num", ascending=False)



        # ======= TABELA ESTILIZADA (apenas visual) =======
        # CORREÇÃO do erro: cada linha é uma Series; usamos get() em vez de .map()
        def _styler(row: pd.Series) -> pd.Series:
            colors = {
                "Contato":   "rgba(0,255,170,.06)",
                "Ferimento": "rgba(0,196,255,.06)",
                "Inalação":  "rgba(187,128,255,.07)",
                "Ingestão":  "rgba(255,200,120,.07)",
            }
            bg = colors.get(row["Tipo"], "rgba(255,255,255,.02)")
            cols = ["Veneno", "Tipo", "CD", "Efeito", "Preço"]
            return pd.Series({c: f"background-color: {bg}" for c in cols})

        mostrar = vis.drop(columns=["Preço_num"])

        # altura dinâmica para exibir todas as linhas sem scroll vertical
        altura = min(1000, int((mostrar.shape[0] + 1) * 36))  # coloca um teto para não estourar a página

        st.dataframe(
            mostrar.style.apply(_styler, axis=1),
            use_container_width=True,
            hide_index=True,
            height=altura,
            column_config={
                "Veneno": st.column_config.TextColumn("Veneno"),
                "Tipo":   st.column_config.TextColumn("Tipo"),
                "CD":     st.column_config.NumberColumn("CD", format="%d"),
                "Efeito": st.column_config.TextColumn("Efeito", width="medium"),
                "Preço":  st.column_config.TextColumn("Preço"),
            }
        )

        st.markdown('</div>', unsafe_allow_html=True)


with tab4:
    ch1, ch2, ch3 = st.columns([2,2,1])
    with ch1:
        st.title('A infancia e crescimento')
        st.write("""
        Em meio às florestas selvagens e hostis de **Lamnor**, nasceu **Quill**, uma pequena goblin de olhos brilhantes e mente inquieta.  
        Diferente da maioria de sua raça, ela não veio de uma tribo — cresceu isolada, numa cabana de madeira coberta de musgo, cercada por árvores e pelo constante som de predadores espreitando.

        Quem a criou foi **Vin’Ya**, uma elfa caçadora de olhar cansado, exilada voluntária que via na solidão a única forma de paz.  
        Vin’Ya ensinou Quill a reconhecer o rastro de uma fera, a evitar o toque das plantas venenosas e a respeitar o ciclo da natureza.  
        Era a provedora, a caçadora, a guardiã.

        Quill, por sua vez, era curiosa demais, e desde criança ouvia uma voz.  
        Um sussurro constante, doce e ameaçador, que se insinuava entre seus pensamentos.  
        Falava sobre mistérios ocultos nas presas e nos espinhos, sobre o poder que dorme dentro do veneno.  
        Nos sonhos, a voz tomava forma: uma **naja colossal**, de escamas negras e olhos que ardiam em vermelho rubro.

        “**Descubra. Teste. Toque. Misture. Aprenda.**” — dizia o sibilo em sua mente.

        Ingênua, Quill contava tudo a Vin’Ya, que reagia sempre com dureza:
        > “Não dê ouvidos à serpente, menina. Ela não é sua amiga.”

        Mas a curiosidade crescia.  
        Quill começou a colher flores tóxicas, a dissecar insetos, a observar o modo como o veneno paralisava e matava.  
        Criou frascos, misturas, experimentos.  
        Com o tempo, construiu sua primeira arma — uma **foice com reservatório de veneno**, a qual chamou de *Presa da Víbora*.

        Vin’Ya, preocupada, tentou intervir. Mas já era tarde.  
        A voz crescia dentro da mente de Quill — já não sussurrava, gritava.  
        Instigava ódio, mentira, trapaça.  
        Convencia-a de que Vin’Ya a prendia por medo, não por amor.

        Certa noite, o sussurro virou comando:
        > “Mostre-me sua lealdade, pequena víbora.”

        Cega pela voz, Quill atacou.  
        Vin’Ya desviou e usou a força do golpe contra ela mesma.  
        Ferida, Quill caiu, o veneno queimando sua própria pele.  
        A elfa apenas disse:
        > “Então você fez sua escolha. Que a selva te ensine o preço dela.”

        Ao cair na inconsciência, Quill viu novamente a naja envolta em sombras:
        > “Embora tenhas falhado, provaste de qual lado estás. Eu te reclamo, filha da traição.”

        Ao despertar, o sangue de Quill ardia.  
        O ferimento havia fechado de forma anormal, as veias pulsavam com uma energia estranha.  
        Vin’Ya se fora.  
        A cabana estava vazia.

        Sozinha e sem saber caçar, a jovem goblin abandonou a selva.  
        Agora caminha em direção à civilização — em busca de refúgio, respostas...  
        e da voz que ainda sussurra em seus sonhos.
        """)
    
    with ch2:
        st.title('A travessia para Arton')
        st.write("""  
        Lamnor nunca foi um bom lugar para alguém como Quill.  
        Mesmo entre goblins, ela era estranha. Pequena demais, feia até demais, com dentes faltando e com olhos que pareciam sempre pensar em algo que ninguém queria saber o que era.  
        Depois que **Vin’Ya** desapareceu, Quill tentou viver entre tribos menores que vagavam perto das ruínas, mas não demorou para ser expulsa.  

        “Essa goblin fala sozinha, coisa boa não é”, diziam.  
        E de fato, ela falava. Baixo, quase sussurrando, respondendo a perguntas que ninguém fazia.  

        A voz — aquela que ela nunca contou a ninguém exceto **Vin'Ya** — era a única que permanecia.  
        > “Segue para o norte. O ar lá é menos podre. Vai onde ainda há homens, e aprende com eles.”  

        Assim começou a jornada.  
        Caminhou por trilhas abandonadas, dormiu em templos queimados e comeu o que achava nas carcaças deixadas por caçadores.  
        Às vezes, encontrava outros viajantes — soldados desgarrados da **Aliança Negra**, ou mercadores desesperados tentando sair do continente.  
        Todos olhavam para ela com nojo ou desprezo.  

        Certa noite, encontrou um grupo de contrabandistas que cruzaria o **Istmo de Hangpharstyth**, o estreito pedaço de terra que ligava **Lamnor** a **Ramnor**.  
        Fingiu ser muda e se ofereceu para carregar mantimentos.  
        Riram dela, mas aceitaram. Afinal, ninguém recusava braços extras.  

        A viagem foi lenta. O istmo era úmido e cheio de insetos asquerosos, e as noites traziam o som distante de tambores goblinóides.  
        Quill quase não dormia.  
        A voz falava o tempo todo:  
        > “Eles te desprezam, mas precisam de ti. Aprende. Observa.”  

        Ela observava.  
        Aprendeu a limpar peixe, a remendar velas de tecido, a reconhecer o gosto do sal que enferruja o metal.  
        Em alguns dias, ajudou a remendar feridas — não por bondade, mas porque queria ver o efeito das ervas que encontrava no caminho.  

        Quando o grupo chegou ao litoral de **Ramnor**, os contrabandistas desembarcaram rápido, sem olhar para trás.  
        Quill ficou ali, com um saco de trapos e uma pequena foice amarrada ao cinto.  
        O mar à frente era imenso, mas a voz ainda estava lá, calma:  
        > “Chegaste, pequena. Agora, rasteja entre eles. Aprende o que fingem esconder.”  

        Ninguém sabia quem ela era, e ninguém se importava.  
        Apenas mais uma criatura feia vinda do sul, dormindo em vielas, roubando o que podia.  
        Mas para Quill, era o começo.  
        O continente novo tinha cheiro de metal e fumaça, e ela sentia que, dessa vez, encontrara um lugar para crescer.  
        """)
    with ch3:
        st.subheader("Vin'Ya")
        st.image('vinya.jpeg')

with tab5:
    IMG = "artonmapa.jpg"  # <- sua imagem do mapa
    W, H = Image.open(IMG).size  # largura, altura em px

    bounds = [[0, 0], [H, W]]  # (y,x) superior-esq -> inferior-dir

    m = folium.Map(
        location=[H/2, W/2],
        crs="Simple",
        tiles=None,
        zoom_start=0,
        zoom_control=True,
        prefer_canvas=True,
    )
    # aceitar zoom fracionado p/ encaixar perfeitamente
    m.options["zoomSnap"] = 0.1
    m.options["zoomDelta"] = 0.1

    # overlay da imagem
    folium.raster_layers.ImageOverlay(
        image=IMG,
        bounds=bounds,
        opacity=1.0,
        interactive=True,
        cross_origin=False,
    ).add_to(m)

    # popup de clique (pixels)
    folium.LatLngPopup().add_to(m)

    # garantir enquadramento inicial
    m.fit_bounds(bounds)
    m.options["maxBounds"] = bounds
    m.options["maxBoundsViscosity"] = 1.0

    # === JS: define minZoom para que a imagem SEMPRE cubra o viewport ===
    template = Template(f"""
    {{% macro script(this, kwargs) %}}
    var map = {m.get_name()};
    var bounds = L.latLngBounds([[0,0],[{H},{W}]]);
    function setMinZoomToCover() {{
    var z = map.getBoundsZoom(bounds, false); // 'false' => bounds cobrem o viewport (sem borda)
    map.setMinZoom(z);
    }}
    setMinZoomToCover();
    map.on('resize', setMinZoomToCover); // recalcula se o container mudar
    {{% endmacro %}}
    """)
    macro = MacroElement()
    macro._template = template
    m.get_root().add_child(macro)

    # render
    st_data = st_folium(m, height=min(900, H), width=None)

    # opcional: ler clique
    if st_data and st_data.get("last_clicked"):
        y = int(st_data["last_clicked"]["lat"])
        x = int(st_data["last_clicked"]["lng"])
        st.caption(f"Coordenadas do clique (pixels): x={x}, y={y}")
