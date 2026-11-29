from utils.relogio import hoje_local
from datetime import date
from html import escape

import streamlit as st

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

from utils.estado import (
    fazer_logout,
    inicializar_estado,
    recarregar_salas,
    usuario_logado,
)
from utils.componentes import injetar_css, renderizar_cabecalho_pagina
from views.login_view import pagina_login
import main


st.set_page_config(
    page_title="Reserva de Salas",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
)

injetar_css()
inicializar_estado()
recarregar_salas()

usuario = usuario_logado()

if usuario is None:
    pagina_login()
    st.stop()


from controllers.sessao_controller import revalidar_usuario

try:
    usuario = revalidar_usuario(usuario)
except PermissionError as erro:
    fazer_logout()
    st.error(str(erro))
    pagina_login()
    st.stop()

if usuario["tipo"] == main.TIPO_LOCATARIO:
    from controllers.favorito_controller import listar_favoritos
    try:
        st.session_state.favoritos = listar_favoritos(usuario)
    except Exception:
        # Não exibir favoritos de uma conta anterior ou fingir uma lista vazia.
        st.error("Não foi possível carregar seus favoritos. Atualize a página.")
        st.stop()

# O administrador usa o painel e a navegação próprios.
if usuario["tipo"] == main.TIPO_ADMIN:
    main.render_pagina("Administração", usuario)
    st.stop()


paginas = main.menu_para(usuario["tipo"])
if not paginas:
    st.error("Este perfil não possui páginas disponíveis.")
    st.stop()

rotulos = {
    "Dashboard": "Início",
    "Mapa do Campus": "Mapa",
    "Buscar Salas": "Buscar salas",
    "Minhas Reservas": "Minhas reservas",
    "Calendário": "Calendário de reservas",
    "Favoritos": "Favoritos",
    "Criar Sala": "Criar sala",
    "Minhas Salas": "Minhas salas",
    "Pedidos de Reserva": "Pedidos de reserva",
    "Perfil": "Perfil",
    "Administração": "Administração",
}

icones = {
    "Dashboard": ":material/home:",
    "Mapa do Campus": ":material/map:",
    "Buscar Salas": ":material/search:",
    "Minhas Reservas": ":material/event_note:",
    "Calendário": ":material/calendar_month:",
    "Favoritos": ":material/favorite:",
    "Criar Sala": ":material/add:",
    "Minhas Salas": ":material/meeting_room:",
    "Pedidos de Reserva": ":material/pending_actions:",
    "Perfil": ":material/account_circle:",
    "Administração": ":material/settings:",
}

if st.session_state.get("pagina_atual") not in paginas:
    st.session_state.pagina_atual = paginas[0]

with st.sidebar:
    st.markdown(
        '<div class="app-brand">▦ &nbsp; Reserva de Salas'
        '<small>Sistema Acadêmico</small></div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="app-menu-label">Menu</div>',
        unsafe_allow_html=True,
    )

    for chave_pagina in paginas:
        texto = rotulos.get(chave_pagina, chave_pagina)
        ativo = st.session_state.pagina_atual == chave_pagina

        if st.button(
            texto,
            key=f"nav_{chave_pagina}",
            icon=icones.get(chave_pagina),
            type="primary" if ativo else "secondary",
            use_container_width=True,
        ):
            st.session_state.pagina_atual = chave_pagina
            st.rerun()

    st.markdown('<div style="height: 1.5rem"></div>', unsafe_allow_html=True)

    nome_usuario = str(usuario.get("nome") or "Usuário")
    tipo_usuario = str(usuario.get("tipo") or "Conta")

    st.markdown(
        '<div class="app-user">'
        f'{escape(nome_usuario)}'
        f'<small>Conta de {escape(tipo_usuario)}</small>'
        '</div>',
        unsafe_allow_html=True,
    )

    if st.button("Sair", icon=":material/logout:", key="sair_app", use_container_width=True):
        fazer_logout()
        st.rerun()


pagina = st.session_state.pagina_atual
rotulo_pagina = rotulos.get(pagina, pagina)

data_atual = hoje_local()
meses = (
    "jan", "fev", "mar", "abr", "mai", "jun",
    "jul", "ago", "set", "out", "nov", "dez",
)
subtitulo = (
    f"{data_atual.day} {meses[data_atual.month - 1]} "
    f"{data_atual.year} · Sistema Acadêmico"
)

renderizar_cabecalho_pagina(rotulo_pagina, subtitulo)
main.render_pagina(pagina, usuario)

