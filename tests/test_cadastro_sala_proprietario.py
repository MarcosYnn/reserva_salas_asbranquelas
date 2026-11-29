from pathlib import Path
from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest


def preparar(monkeypatch, pagina="Criar Sala", perfil="Proprietário"):
    import main
    from controllers import sessao_controller
    from utils import estado

    usuario = {"id": "dono-1", "login": "dono@example.com",
               "nome": "Proprietário Teste", "tipo": perfil}
    monkeypatch.setattr(sessao_controller, "revalidar_usuario", lambda conta: conta)
    monkeypatch.setattr(estado, "inicializar_estado", lambda: None)
    monkeypatch.setattr(estado, "recarregar_salas", lambda: None)
    monkeypatch.setattr(estado, "usuario_logado", lambda: usuario)
    monkeypatch.setattr(main, "listar_reservas_usuario", lambda conta: [])
    monkeypatch.setattr(main, "renderizar_reservas", lambda *args, **kwargs: None)
    salvar = Mock()
    monkeypatch.setattr(main, "adicionar_sala", salvar)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"))
    app.session_state["usuario"] = usuario
    app.session_state["pagina_atual"] = pagina
    app.session_state["salas"] = []
    app.run()
    assert not app.exception
    return app, salvar


def clicar(app, chave):
    next(botao for botao in app.button if botao.key == chave).click().run()
    assert not app.exception


def test_menu_proprietario_segue_ordem_solicitada(monkeypatch):
    app, _ = preparar(monkeypatch, pagina="Dashboard")
    assert [botao.key for botao in app.sidebar.button] == [
        "nav_Dashboard", "nav_Criar Sala", "nav_Minhas Salas", "nav_Mapa do Campus",
        "nav_Pedidos de Reserva", "nav_Perfil", "sair_app",
    ]


def test_gerenciar_salas_permanece_acessivel_pelo_inicio(monkeypatch):
    app, _ = preparar(monkeypatch, pagina="Dashboard")
    clicar(app, "acoes_proprietario_Gerenciar salas")
    assert app.session_state["pagina_atual"] == "Minhas Salas"
    assert any("Criar sala" in aviso.value for aviso in app.caption)


def test_pagina_invalida_abre_inicio(monkeypatch):
    app, _ = preparar(monkeypatch, pagina="pagina-antiga")
    assert app.session_state["pagina_atual"] == "Dashboard"


@pytest.mark.parametrize("atalho", ["nav_Criar Sala", "acoes_proprietario_Cadastrar sala"])
def test_cadastro_abre_pelo_menu_e_pelo_inicio(monkeypatch, atalho):
    app, _ = preparar(monkeypatch, pagina="Dashboard")
    assert not any(campo.label == "Nome da sala" for campo in app.text_input)
    clicar(app, atalho)
    assert app.session_state["pagina_atual"] == "Criar Sala"
    assert any(campo.label == "Nome da sala" for campo in app.text_input)
    assert any(campo.label == "Capacidade" for campo in app.number_input)


def test_salvar_envia_dados_e_vincula_sala_ao_proprietario_logado(monkeypatch):
    app, salvar = preparar(monkeypatch)
    app.text_input[0].set_value("  Laboratório de Redes  ")
    app.text_input[1].set_value("  Bloco B  ")
    app.number_input[0].set_value(30)
    next(campo for campo in app.checkbox if campo.label == "Wi-Fi").check()
    next(campo for campo in app.checkbox if campo.label == "Projetor").check()
    next(botao for botao in app.button if botao.label == "Salvar sala").click().run()
    assert not app.exception
    salvar.assert_called_once_with(
        nome="Laboratório de Redes", capacidade=30, localizacao="Bloco B",
        proprietario="dono@example.com", recursos_marcados=["projetor", "internet"],
    )
    assert any("cadastrada com sucesso" in aviso.value for aviso in app.success)


def test_nome_vazio_nao_envia_cadastro(monkeypatch):
    app, salvar = preparar(monkeypatch)
    next(botao for botao in app.button if botao.label == "Salvar sala").click().run()
    salvar.assert_not_called()
    assert any("Informe o nome da sala" in aviso.value for aviso in app.error)


def test_falha_ao_salvar_mostra_erro_sem_sucesso(monkeypatch):
    app, salvar = preparar(monkeypatch)
    salvar.side_effect = RuntimeError("Serviço indisponível")
    app.text_input[0].set_value("Sala Teste")
    next(botao for botao in app.button if botao.label == "Salvar sala").click().run()
    assert not app.exception
    assert any("Serviço indisponível" in aviso.value for aviso in app.error)
    assert not app.success


@pytest.mark.parametrize("perfil", ["Locatário", "Administrador"])
def test_cadastro_nao_e_exposto_a_outros_perfis(perfil, monkeypatch):
    import main
    from controllers import sessao_controller

    assert "Criar Sala" not in main.menu_para(perfil)
    monkeypatch.setattr(sessao_controller, "revalidar_usuario", lambda conta: conta)
    salvar = Mock()
    monkeypatch.setattr(main, "adicionar_sala", salvar)
    app = AppTest.from_string(f'''
from main import pagina_criar_sala
pagina_criar_sala({{"tipo": {perfil!r}}})
''').run()
    assert not app.exception
    assert any("Acesso negado" in aviso.value for aviso in app.error)
    assert not app.text_input
    salvar.assert_not_called()
