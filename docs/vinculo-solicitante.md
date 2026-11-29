# Identificação institucional do solicitante

## Comportamento

O cadastro completo em Administração inclui o cargo Aluno, Professor ou um dos cargos administrativos existentes. O administrador pode preencher ou corrigir esse campo em Usuários cadastrados. Contas antigas podem permanecer com vínculo não informado até sua atualização.

Cargo e perfil de acesso são dados diferentes. Alunos e professores solicitam reservas com o perfil Locatário. O cargo não muda autorizações, prioridade, aprovação ou regras de conflito.

Ao autenticar e revalidar uma sessão, o sistema carrega o cargo salvo no Firestore. A criação de uma reserva usa o nome e o cargo revalidados, junto ao UID do solicitante. O modelo valida o cargo e grava `solicitante_cargo` no documento da reserva.

Os detalhes compartilhados pelas telas de reservas exibem, por exemplo, `Solicitante: João Sousa — Professor`. A reserva conserva o cargo do momento do pedido. Registros antigos sem o campo exibem `Vínculo não informado`; não há migração automática ou inferência do vínculo pelo nome.

A edição administrativa preserva os demais campos do documento do usuário, como telefone, departamento e CPF. Se a atualização do Firebase Authentication falhar, o perfil anterior é restaurado.

## Validação manual após integrar

1. Em Administração, criar um usuário com cargo Aluno e perfil Locatário.
2. Entrar com essa conta e solicitar uma sala para um horário futuro.
3. Na conta administrativa, abrir Reservas e conferir o nome e o cargo Aluno.
4. Em Usuários cadastrados, alterar o cargo para Professor.
5. Solicitar outra reserva em horário diferente. Conferir Professor na nova reserva e Aluno na anterior.
6. Conferir uma reserva antiga sem o campo: deve mostrar Vínculo não informado.

Os testes automatizados usam Firestore e Authentication simulados e AppTest. A persistência na aplicação publicada deve ser conferida pelos passos acima após a integração.
