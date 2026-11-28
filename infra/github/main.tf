# O que o Terraform cuida no repositório (infra/github/README.md explica cada um e o passo a passo). A permissão de cada
# workflow (só leitura, a não ser o que ele pede) fica no próprio workflow, conferida pelo tests/test_ci.py: o provedor
# 6.4 não tem um recurso para o padrão do repositório.

# 1. Só as actions do próprio GitHub (actions/checkout, setup-python, upload- e download-artifact), as únicas que os
#    workflows usam: uma action de terceiro, que rodaria com o token do repositório, não roda sem passar por aqui. As
#    ferramentas de segurança (gitleaks, trivy) rodam como programa ou contêiner com versão fixa, não como action.
resource "github_actions_repository_permissions" "lastrea" {
  repository      = var.repositorio
  enabled         = true
  allowed_actions = "selected"
  allowed_actions_config {
    github_owned_allowed = true
    verified_allowed     = false
    patterns_allowed     = []
  }
}

# 2. O rótulo das issues que a recaptura diária abre (.github/workflows/recaptura.yml usa o mesmo nome e a mesma cor).
resource "github_issue_label" "recaptura" {
  repository  = var.repositorio
  name        = "recaptura"
  color       = "FBCA04"
  description = "o R1 achou uma fonte mudada ou fora do ar"
}

# 3. O main protegido: só por pull request, com os quatro jobs da qualidade verdes e atualizados com o main, sem push
#    forçado e sem apagar o ramo; vale também para o dono (enforce_admins). Nenhuma aprovação exigida: o Daniel é o
#    único autor, e o GitHub não deixa ninguém aprovar o próprio pull request.
resource "github_branch_protection" "main" {
  count          = var.proteger_main ? 1 : 0
  repository_id  = var.repositorio
  pattern        = "main"
  enforce_admins = true

  required_status_checks {
    strict = true
    contexts = [
      "ruff (o padrão do código)",               # job ruff da qualidade.yml
      "verify (Windows, sem o Ollama)",          # job verify da qualidade.yml
      "navegador (Linux, o painel no Chromium)", # job navegador da qualidade.yml
      "docker (o Ollama, a API e o chat)",       # job docker da qualidade.yml
    ]
  }

  required_pull_request_reviews {
    required_approving_review_count = 0
  }

  allows_force_pushes = false
  allows_deletions    = false
}
