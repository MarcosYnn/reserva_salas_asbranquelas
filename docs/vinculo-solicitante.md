# Identificação institucional do solicitante

## Comportamento

O cadastro completo em Administração inclui o cargo Aluno, Professor ou um dos cargos administrativos existentes. O administrador pode preencher ou corrigir esse campo em Usuários cadastrados. Contas antigas podem permanecer com vínculo não informado até sua atualização.

Cargo e perfil de acesso são dados diferentes. Alunos e professores solicitam reservas com o perfil Locatário. O cargo não muda autorizações, prioridade, aprovação ou regras de conflito.

Ao autenticar e revalidar uma sessão, o sistema carrega o cargo salvo no Firestore. A criação de uma reserva usa o nome e o cargo revalidados, junto ao UID do solicitante. O modelo valida o cargo e grava `solicitante_cargo` no documento da reserva.

Os detalhes compartilhados pelas telas de reservas exibem, por exemplo, `Solicitante: João Sousa — Professor`. Depois de filtrar as reservas pelas permissões do perfil, a consulta busca o cadastro atual pelo UID de cada solicitante. Nome e cargo atuais aparecem também em pedidos antigos ao abrir ou atualizar a página. Cada UID é consultado uma vez por listagem; apenas nome e cargo são acrescentados ao resultado, sem copiar CPF, telefone ou e-mail.

Os documentos das reservas continuam guardando os dados do momento do pedido, sem regravação em massa. Se a conta foi excluída ou a reserva não possui UID, a identificação registrada é mantida. Um cadastro existente sem cargo mostra `Vínculo não informado`, mesmo que a reserva tenha um cargo antigo. Não há associação pelo nome ou e-mail. Se a consulta do cadastro falhar, a tela apresenta o erro de carregamento, sem fingir que dados antigos estão atualizados.

A edição administrativa preserva os demais campos do documento do usuário, como telefone, departamento e CPF. Se a atualização do Firebase Authentication falhar, o perfil anterior é restaurado.

## Validação manual após integrar

1. Em Administração, criar um usuário com cargo Aluno e perfil Locatário.
2. Entrar com essa conta e solicitar uma sala para um horário futuro.
3. Na conta administrativa, abrir Reservas e conferir o nome e o cargo Aluno.
4. Em Usuários cadastrados, alterar o cargo para Professor.
5. Abrir novamente Reservas e conferir Professor também na reserva anterior. Alterar o nome e confirmar que ele também aparece atualizado na consulta. Opcionalmente, fazer uma nova reserva em outro horário e conferir os dados atuais.
6. Conferir uma reserva antiga sem o campo: ela deve mostrar o cargo atual se o UID encontrar o cadastro. Se a conta não tiver cargo preenchido, deve mostrar Vínculo não informado.

Os testes automatizados usam Firestore e Authentication simulados e AppTest. A persistência na aplicação publicada deve ser conferida pelos passos acima após a integração.
