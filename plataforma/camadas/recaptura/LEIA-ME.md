# operacao/ferramentas/recaptura: o R1, a recaptura diária das fontes

**O problema que resolve.** As quatro fontes da Lastrea foram salvas em 11/10/2026. Se a Receita, o FGC, o Tesouro
Direto ou a B3 mudarem uma regra, a base continua servindo a versão antiga sem saber. A recaptura diária torna essa
falha visível: baixa as fontes, compara o SHA-256 com o conferido e, se mudou, diz **quais unidades** mudaram.

| Arquivo | O que é |
|---|---|
| `recapturar.py` | baixa as 4 fontes do manifesto congelado; se o SHA-256 mudou, refaz Bronze e Silver dessa fonte numa pasta de trabalho, com os mesmos extratores do experimento, e compara unidade por unidade; grava as tabelas Delta `recaptura_fontes` e `recaptura_quarentena` no histórico do lakehouse (`plataforma/camadas/lakehouse/historico/`); emite o alerta de frescor |
| `rodar.ps1` | o que a tarefa agendada roda: a recaptura e a atualização da Selic (R2, `operacao\ferramentas\selic`), com o registro no `recaptura.log` |
| `agendar.ps1` | cria (ou, com `-Remover`, apaga) a tarefa diária no Agendador de Tarefas do Windows, às 7h13 |

## Como usar (no notebook; a nuvem não alcança os sites)

```powershell
python plataforma\camadas\recaptura\recapturar.py            # uma recaptura agora
python plataforma\camadas\recaptura\recapturar.py --frescor  # só o alerta (sem baixar)
powershell -ExecutionPolicy Bypass -File plataforma\camadas\recaptura\agendar.ps1   # agendar todo dia (você decide)
python plataforma\camadas\lakehouse\lakehouse.py sql "SELECT data, fonte, ok, mudou, unidades_em_quarentena FROM recaptura_fontes ORDER BY em DESC"
python plataforma\camadas\lakehouse\lakehouse.py sql "SELECT * FROM recaptura_quarentena"
python plataforma\camadas\lakehouse\lakehouse.py versoes recaptura_fontes                # uma versão por dia (time travel)
```

## As decisões, explicadas

- **Quarentena, e não troca automática.** Uma unidade que mudou não substitui a conferida sozinha: a resposta certa
  passou a ser outra, e o gabarito também. Ela fica registrada em `recaptura_quarentena` até nova conferência, e o
  alerta avisa que a base pode estar desatualizada naquele ponto. É a mesma regra da Gold: o que não foi conferido
  não é publicado.
- **Os mesmos extratores.** A comparação usa o `base.ingerir` e o `base.construir_silver` congelados, numa pasta de
  trabalho. O teste prova que, com os arquivos originais, a reconstrução dá a Silver congelada idêntica (zero
  mudanças): sem isso, uma versão diferente do extrator de PDF daria alarme falso todo dia.
- **Frescor.** Uma fonte sem captura bem-sucedida há mais de 2 dias gera alerta (site fora do ar, endereço que
  mudou, notebook desligado).
- **A pasta `pesquisa/estudo1/` não muda.** O experimento do TCC continua avaliado sobre as fontes de 11/10/2026; a
  recaptura é a operação da Lastrea depois disso.

- **O que não se regenera.** `capturas/AAAA-MM-DD/` (o arquivo que mudou, como o site o publicou) e o histórico do
  lakehouse são a prova do que aconteceu naquele dia: ficam fora do Git, e a cópia é a do OneDrive. `trabalho/` é
  rascunho e pode ser apagado.

Teste: `python testes\test_recaptura.py` (sem rede; troca o download pelos arquivos da Landing).
