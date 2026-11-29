import streamlit as st
from utils.vinculo import CARGOS

from controllers.usuario_firebase_controller import (
    atualizar_usuario_admin,
    excluir_usuario_admin,
    listar_usuarios_admin,
)
from utils.estado import (
    TIPO_ADMIN,
    TIPO_LOCATARIO,
    TIPO_PROPRIETARIO,
)


PERFIS = [TIPO_LOCATARIO, TIPO_PROPRIETARIO, TIPO_ADMIN]
STATUS = ["ativo", "inativo"]


def _mostrar_erro(erro):
    st.error(str(erro))


def renderizar_admin_usuarios(usuario_atual):
    st.markdown('<div class="titulo">Usuários cadastrados</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="subtitulo">Consulte e gerencie as contas cadastradas no sistema.</div>',
        unsafe_allow_html=True,
    )

    st.subheader("Contas cadastradas")

    try:
        usuarios = listar_usuarios_admin(usuario_atual)
    except Exception as erro:
        _mostrar_erro(erro)
        return

    if not usuarios:
        st.info("Ainda não há usuários no Firebase.")
        return

    for dados in usuarios:
        uid = dados["uid"]
        nome_atual = dados.get("nome", "")
        email_atual = dados.get("email", "")

        with st.expander(f"{nome_atual} — {email_atual}"):
            st.caption(f"UID: {uid}")

            with st.form(f"form_editar_{uid}"):
                nome = st.text_input(
                    "Nome",
                    value=nome_atual,
                    key=f"nome_{uid}",
                )
                email = st.text_input(
                    "E-mail",
                    value=email_atual,
                    key=f"email_{uid}",
                )

                perfil_atual = dados.get("perfil")
                indice_perfil = (
                    PERFIS.index(perfil_atual)
                    if perfil_atual in PERFIS
                    else 0
                )
                perfil = st.selectbox(
                    "Perfil",
                    PERFIS,
                    index=indice_perfil,
                    key=f"perfil_{uid}",
                )

                status_atual = dados.get("status", "ativo")
                indice_status = (
                    STATUS.index(status_atual)
                    if status_atual in STATUS
                    else 0
                )
                status = st.selectbox(
                    "Status",
                    STATUS,
                    index=indice_status,
                    key=f"status_{uid}",
                )

                cargos = [""] + list(CARGOS)
                cargo_atual = dados.get("cargo") or ""
                cargo = st.selectbox(
                    "Função / Cargo", cargos,
                    index=cargos.index(cargo_atual) if cargo_atual in cargos else 0,
                    format_func=lambda valor: valor or "Vínculo não informado",
                    key=f"cargo_{uid}",
                    help="Identificação institucional; não altera as permissões de acesso.",
                )

                salvar = st.form_submit_button("Salvar alterações")

            if salvar:
                try:
                    atualizar_usuario_admin(
                        usuario_atual, uid, nome, email, perfil, status, cargo=cargo
                    )
                    st.success("Usuário atualizado.")
                    st.rerun()
                except Exception as erro:
                    _mostrar_erro(erro)

            confirmar_exclusao = st.checkbox(
                "Confirmo que quero excluir esta conta.",
                key=f"confirmar_exclusao_{uid}",
            )
            if st.button(
                "Excluir usuário",
                key=f"excluir_{uid}",
                disabled=not confirmar_exclusao,
            ):
                try:
                    excluir_usuario_admin(usuario_atual, uid)
                    st.success("Usuário excluído do Firebase.")
                    st.rerun()
                except Exception as erro:
                    _mostrar_erro(erro)

