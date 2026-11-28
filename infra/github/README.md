# infra/github: o GitHub da Lastrea como código (doc 38, E9)

O Terraform descreve, em arquivos `.tf`, como o repositório deve estar configurado; o `terraform apply` deixa o
GitHub igual aos arquivos, e o `terraform plan` mostra a diferença antes. A configuração deixa de ser uma sequência de
cliques que ninguém lembra e vira texto versionado, revisável e repetível (infraestrutura como código).

## O que ele cuida

| Recurso | O quê | Por quê |
|---|---|---|
| `github_actions_repository_permissions` | só as actions do próprio GitHub (`actions/*`) rodam | uma action de terceiro roda com o token do repositório; os workflows da Lastrea só usam as do GitHub, e as ferramentas de segurança (gitleaks, trivy) rodam como programa com versão fixa |
| `github_issue_label` | o rótulo `recaptura` | o mesmo nome e a mesma cor que a recaptura diária usa nas issues |
| `github_branch_protection` | o `main` só por pull request, com os quatro jobs da qualidade verdes (ruff, verify, navegador e docker), sem push forçado; vale também para o dono | o que chega ao `main` passou pelas mesmas conferências; **desligado** (`proteger_main = false`), ver abaixo |

A permissão de cada workflow (só leitura, a não ser o que ele pede) fica no próprio workflow, conferida pelo
`tests/test_ci.py`: o provedor 6.4 não tem um recurso para o padrão do repositório.

**Por que a proteção do `main` está desligada.** O GitHub só oferece a proteção de ramo em repositório **privado** no
plano Pro; no gratuito, só em repositório público (a API respondeu, em 23/11: "Upgrade to GitHub Pro or make this
repository public"). O Pro é gratuito para estudantes, pelo GitHub Student Developer Pack. Com o Pro ativo, ligue com
`-var proteger_main=true` (passo 5). **Decisão do Daniel em 24/11: ficar no gratuito**; a proteção continua escrita,
pronta para um dia, e o `main` recebe o ramo de trabalho só por pull request, por combinação.

## Passo a passo (no Windows, uma vez)

1. Instale o Terraform: `winget install Hashicorp.Terraform` (feche e abra o PowerShell depois).
2. Crie um token só para isto, você mesmo, em github.com → Settings → Developer settings → Personal access tokens →
   **Fine-grained tokens** → Generate new token: só o repositório `Lastrea`; permissões **Administration: Read and
   write** e **Issues: Read and write** (o Metadata vem junto); validade de 7 dias.
3. Na pasta, com o token só nesta janela (o `Read-Host` não grava o token no histórico do PowerShell):

   ```powershell
   cd C:\Lastrea\lastrea\infra\github
   $env:GITHUB_TOKEN = Read-Host "cole o token"
   terraform init
   terraform plan
   ```

   O `plan` tem de mostrar **2 a criar** (a permissão das actions e o rótulo) e nada a destruir.
4. `terraform apply` e responda `yes`. Se ele disser que o rótulo `recaptura` já existe (a recaptura diária o cria na
   primeira issue), traga-o para o Terraform e repita:
   `terraform import github_issue_label.recaptura Lastrea:recaptura` e `terraform apply`.
5. Com o Pro: `terraform apply -var proteger_main=true`. Depois disso, o `main` só muda por pull request com o
   Actions verde; o `terraform plan` sem diferença confirma.

O estado (`terraform.tfstate`) e a pasta `.terraform/` ficam só no seu computador (estão no `.gitignore`); o
`.terraform.lock.hcl`, que o `init` cria, fixa a versão do provedor e pode ir para o Git. Validado em 23/11 com o
OpenTofu 1.8.5 e o provedor 6.4.0 (`validate` com a proteção ligada e desligada); o `plan` precisa do token.
