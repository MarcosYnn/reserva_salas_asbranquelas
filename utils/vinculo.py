"""Cargo institucional, separado do perfil que determina as permissões."""

CARGOS = (
    "Aluno", "Professor", "Assistente Administrativo", "Coordenador",
    "Técnico", "Outro",
)


def normalizar_cargo(cargo):
    if cargo is None:
        return ""
    if not isinstance(cargo, str):
        raise ValueError("Selecione um cargo válido.")
    cargo = cargo.strip()
    if cargo and cargo not in CARGOS:
        raise ValueError("Selecione um cargo válido.")
    return cargo
