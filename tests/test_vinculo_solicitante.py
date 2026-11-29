from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest

from controllers import reserva_controller, sessao_controller, usuario_firebase_controller
from models import reserva_firebase_model, usuario_firebase_model
from tests.firestore_fake import FirestoreFake
from tests.test_navegacao_admin import preparar


@pytest.fixture
def ambiente(monkeypatch):
    banco = FirestoreFake({
        "usuarios/u1": dict(usuario="joao", nome="João Sousa", email="joao@example.com",
                            perfil="Locatário", status="ativo", cargo="Professor",
                            departamento="Tecnologia", telefone="123"),
        "salas/s1": dict(id="s1", nome="Laboratório", proprietario="dono"),
    })
    for modelo in [reserva_firebase_model, usuario_firebase_model]:
        monkeypatch.setattr(modelo, "obter_firestore", lambda: banco)
    monkeypatch.setattr(reserva_firebase_model, "agora_local", lambda: datetime(2030, 5, 10, 12))
    monkeypatch.setattr(usuario_firebase_model, "obter_app_firebase", lambda: None)
    monkeypatch.setattr(sessao_controller, "obter_app_firebase", lambda: None)
    conta = SimpleNamespace(uid="u1", email="joao@example.com", disabled=False, email_verified=True)
    monkeypatch.setattr(sessao_controller.auth, "get_user", lambda *a, **k: conta)
    monkeypatch.setattr(usuario_firebase_model.auth, "update_user", Mock())
    return banco


def reservar(cargo_sessao="Aluno", inicio="09:00", fim="10:00"):
    return reserva_controller.criar_pedido_reserva(
        dict(id="u1", tipo="Locatário", login="joao", nome="Nome antigo", cargo=cargo_sessao),
        dict(id="s1", nome="Laboratório", proprietario="dono"),
        "2030-05-11", inicio, fim,
    )


@pytest.mark.parametrize("cargo", ["Aluno", "Professor"])
def test_reserva_usa_nome_e_cargo_revalidados_do_cadastro(ambiente, cargo):
    ambiente.data["usuarios/u1"]["cargo"] = cargo
    identificador = reservar(cargo_sessao="Outro")
    reserva = reserva_firebase_model.buscar_reserva(identificador)
    assert reserva["solicitante_nome"] == "João Sousa"
    assert reserva["solicitante_cargo"] == cargo
    assert ambiente.data["usuarios/u1"]["perfil"] == "Locatário"


def test_modelo_preserva_historico_mas_consulta_exibe_cargo_atual(ambiente):
    anterior = reservar()
    ambiente.data["usuarios/u1"]["cargo"] = "Aluno"
    novo = reservar(inicio="10:00", fim="11:00")
    assert reserva_firebase_model.buscar_reserva(anterior)["solicitante_cargo"] == "Professor"
    assert reserva_firebase_model.buscar_reserva(novo)["solicitante_cargo"] == "Aluno"
    atuais = reserva_controller.listar_reservas_usuario(
        {"id": "u1", "tipo": "Locatário", "login": "joao"},
    )
    assert {reserva["solicitante_cargo"] for reserva in atuais} == {"Aluno"}


def test_conta_antiga_sem_cargo_nao_herda_cargo_da_sessao(ambiente):
    del ambiente.data["usuarios/u1"]["cargo"]
    identificador = reservar(cargo_sessao="Professor")
    assert reserva_firebase_model.buscar_reserva(identificador)["solicitante_cargo"] == ""


@pytest.mark.parametrize("cargo", ["Administrador", 42, {}])
def test_cargo_invalido_nao_grava_reserva(ambiente, cargo):
    with pytest.raises(ValueError, match="cargo"):
        reserva_firebase_model.criar_reserva(
            "s1", "Laboratório", "dono", "u1", "João", "2030-05-11",
            "09:00", "10:00", solicitante_cargo=cargo,
        )
    assert not any(chave.startswith("reservas/") for chave in ambiente.data)


def test_edicao_do_cargo_preserva_demais_dados_do_cadastro(ambiente):
    usuario_firebase_model.atualizar_usuario(
        "u1", "joao", "João Sousa", "joao@example.com", "Locatário", "ativo", cargo="Aluno",
    )
    dados = ambiente.data["usuarios/u1"]
    assert dados["cargo"] == "Aluno"
    assert dados["telefone"] == "123"
    assert dados["departamento"] == "Tecnologia"
    # Chamadas antigas que não enviam cargo também preservam o vínculo.
    usuario_firebase_model.atualizar_usuario(
        "u1", "joao", "João Atualizado", "joao@example.com", "Locatário", "ativo",
    )
    assert ambiente.data["usuarios/u1"]["cargo"] == "Aluno"


def test_falha_no_auth_restaura_cargo_e_outros_dados(ambiente, monkeypatch):
    antes = dict(ambiente.data["usuarios/u1"])
    monkeypatch.setattr(usuario_firebase_model.auth, "update_user", Mock(side_effect=RuntimeError("Indisponível")))
    with pytest.raises(RuntimeError):
        usuario_firebase_model.atualizar_usuario(
            "u1", "joao", "João Sousa", "joao@example.com", "Locatário", "ativo", cargo="Aluno",
        )
    assert ambiente.data["usuarios/u1"] == antes


def test_apenas_admin_pode_editar_cargo(ambiente):
    with pytest.raises(PermissionError):
        usuario_firebase_controller.atualizar_usuario_admin(
            dict(id="u1", tipo="Locatário", login="joao"), "outra-conta",
            "Ana", "ana@example.com", "Locatário", "ativo", cargo="Professor",
        )


@pytest.mark.parametrize("cargo", ["Aluno", "Professor"])
def test_criacao_administrativa_persiste_cargo_no_firebase_simulado(ambiente, monkeypatch, cargo):
    monkeypatch.setattr(sessao_controller, "revalidar_usuario", lambda conta: conta)
    monkeypatch.setattr(usuario_firebase_model.auth, "create_user", lambda **kw: SimpleNamespace(uid="novo"))
    uid = usuario_firebase_controller.criar_usuario_admin(
        {"id": "admin", "tipo": "Administrador"}, "Maria", "maria@example.com",
        "Teste@12345", "Teste@12345", "Locatário", usuario="maria",
        dados_adicionais={"cargo": cargo, "departamento": "Outro"},
    )
    assert uid == "novo"
    assert ambiente.data["usuarios/novo"]["cargo"] == cargo
    assert ambiente.data["usuarios/novo"]["perfil"] == "Locatário"


def test_admin_atualiza_vinculo_de_conta_existente(ambiente, monkeypatch):
    monkeypatch.setattr(sessao_controller, "revalidar_usuario", lambda conta: conta)
    usuario_firebase_controller.atualizar_usuario_admin(
        {"id": "admin", "tipo": "Administrador"}, "u1",
        "João Sousa", "joao@example.com", "Locatário", "ativo", cargo="Aluno",
    )
    assert ambiente.data["usuarios/u1"]["cargo"] == "Aluno"
    assert ambiente.data["usuarios/u1"]["departamento"] == "Tecnologia"


@pytest.mark.parametrize("cargo", ["Aluno", "Professor", None])
def test_detalhes_mostram_vinculo_ou_fallback(cargo):
    registro = dict(solicitante_nome="João Sousa")
    if cargo:
        registro["solicitante_cargo"] = cargo
    app = AppTest.from_string(f'''
from views.reserva_view import _mostrar_reserva
_mostrar_reserva({registro!r})
''').run()
    assert not app.exception
    assert f"**Solicitante:** João Sousa — {cargo or 'Vínculo não informado'}" in [x.value for x in app.markdown]


def test_tela_reflete_nome_e_cargo_atualizados_em_reserva_antiga(ambiente):
    ambiente.data["reservas/antiga"] = dict(
        solicitante_uid="u1", solicitante_nome="Nome antigo", sala_id="s1",
        sala_nome="Laboratório", data="2030-05-11", hora_inicio="09:00",
        hora_fim="10:00", status="Pendente",
    )
    app = AppTest.from_string('''
from views.reserva_view import renderizar_reservas
renderizar_reservas({"id":"u1", "tipo":"Locatário", "login":"joao"})
''').run()
    assert not app.exception
    assert "**Solicitante:** João Sousa — Professor" in [x.value for x in app.markdown]
    ambiente.data["usuarios/u1"].update(nome="João Atualizado", cargo="Aluno")
    app.run()
    assert not app.exception
    assert "**Solicitante:** João Atualizado — Aluno" in [x.value for x in app.markdown]
    assert ambiente.data["reservas/antiga"]["solicitante_nome"] == "Nome antigo"
    assert "solicitante_cargo" not in ambiente.data["reservas/antiga"]


def test_remocao_do_cargo_exibe_vinculo_nao_informado(ambiente):
    identificador = reservar()
    ambiente.data["usuarios/u1"]["cargo"] = ""
    consulta = reserva_controller.listar_reservas_usuario(
        {"id":"u1", "tipo":"Locatário", "login":"joao"},
    )
    assert consulta[0]["solicitante_cargo"] == ""
    assert reserva_firebase_model.buscar_reserva(identificador)["solicitante_cargo"] == "Professor"


def test_consulta_por_uid_uma_vez_por_pessoa_sem_expor_outros_dados(monkeypatch):
    buscar = Mock(return_value=dict(nome="Atual", cargo="Professor", cpf="privado", email="privado"))
    monkeypatch.setattr(reserva_controller.usuario_model, "buscar_usuario", buscar)
    original = [dict(solicitante_uid="u1", solicitante_nome="Antigo") for _ in range(3)]
    resultado = reserva_controller._com_solicitantes_atuais(original)
    buscar.assert_called_once_with("u1")
    assert {r["solicitante_nome"] for r in resultado} == {"Atual"}
    assert all("cpf" not in r and "email" not in r for r in resultado)
    assert all(r["solicitante_nome"] == "Antigo" for r in original)


def test_conta_excluida_ou_reserva_sem_uid_preserva_identificacao_registrada(monkeypatch):
    buscar = Mock(return_value=None)
    monkeypatch.setattr(reserva_controller.usuario_model, "buscar_usuario", buscar)
    registros = [dict(solicitante_uid="excluido", solicitante_nome="João", solicitante_cargo="Aluno"),
                 dict(solicitante_nome="Sem UID")]
    assert reserva_controller._com_solicitantes_atuais(registros) == registros
    buscar.assert_called_once_with("excluido")


@pytest.mark.parametrize("perfil,login", [("Locatário", "joao"), ("Proprietário", "dono")])
def test_so_consulta_identificacao_de_reservas_autorizadas(ambiente, monkeypatch, perfil, login):
    monkeypatch.setattr(sessao_controller, "revalidar_usuario", lambda conta: conta)
    monkeypatch.setattr(reserva_controller.sala_model, "listar_salas", lambda: [
        dict(id="s1", proprietario="dono"), dict(id="s2", proprietario="outro"),
    ])
    ambiente.data["reservas/propria"] = dict(solicitante_uid="u1", sala_id="s1")
    ambiente.data["reservas/alheia"] = dict(solicitante_uid="u2", sala_id="s2")
    buscar = Mock(return_value=dict(nome="João", cargo="Professor"))
    monkeypatch.setattr(reserva_controller.usuario_model, "buscar_usuario", buscar)
    resultado = reserva_controller.listar_reservas_usuario(dict(id="u1", tipo=perfil, login=login))
    assert [r["id"] for r in resultado] == ["propria"]
    buscar.assert_called_once_with("u1")


def test_falha_ao_consultar_cadastro_nao_finge_dados_atualizados(monkeypatch):
    monkeypatch.setattr(reserva_controller.usuario_model, "buscar_usuario", Mock(side_effect=RuntimeError("Indisponível")))
    with pytest.raises(RuntimeError, match="Indisponível"):
        reserva_controller._com_solicitantes_atuais([dict(solicitante_uid="u1")])


@pytest.mark.parametrize("cargo", ["Aluno", "Professor"])
def test_cadastro_completo_encaminha_cargo_sem_alterar_perfil(monkeypatch, cargo):
    from views import admin_cadastro_figma
    salvar = Mock()
    monkeypatch.setattr(admin_cadastro_figma, "criar_usuario_admin", salvar)
    app, _ = preparar(monkeypatch, pagina="Administração")
    valores = {"Nome completo *": "João Sousa", "CPF *": "12345678900",
               "E-mail institucional *": "joao@example.com", "Telefone *": "123",
               "Nome de usuário *": "joao", "Senha provisória *": "Teste@12345",
               "Confirmar senha *": "Teste@12345"}
    for campo in app.text_input:
        campo.set_value(valores[campo.label])
    app.date_input[0].set_value(date(2000, 1, 1))
    next(x for x in app.selectbox if x.label == "Função / Cargo *").set_value(cargo)
    next(x for x in app.button if x.label == "💾 Salvar cadastro").click().run()
    assert not app.exception
    salvar.assert_called_once()
    assert salvar.call_args.kwargs["dados_adicionais"]["cargo"] == cargo
    assert salvar.call_args.args[5] == "Locatário"
