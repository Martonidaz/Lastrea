variable "dono" {
  description = "A conta dona do repositório"
  type        = string
  default     = "Martonidaz"
}

variable "repositorio" {
  description = "O repositório da Lastrea"
  type        = string
  default     = "Lastrea"
}

variable "proteger_main" {
  description = <<-EOT
    O main só aceita pull request com os quatro jobs da qualidade verdes. O GitHub só oferece a proteção de ramo em
    repositório privado no plano Pro (no gratuito, só em repositório público): ligue (true) quando a conta tiver o Pro,
    que é gratuito para estudantes (GitHub Student Developer Pack). Desligada, nada é criado.
  EOT
  type        = bool
  default     = false
}
