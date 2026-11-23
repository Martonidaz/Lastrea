# O GitHub da Lastrea como código (doc 38, E9). O provedor oficial do GitHub; o token vem da variável GITHUB_TOKEN
# (nunca escrito aqui): infra/github/README.md.
terraform {
  required_version = ">= 1.6"
  required_providers {
    github = {
      source  = "integrations/github"
      version = "~> 6.4"
    }
  }
}

provider "github" {
  owner = var.dono
}
