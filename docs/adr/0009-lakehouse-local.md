# ADR-0009: Lakehouse local (L1): tabelas Delta gravadas pelo delta-rs e SQL pelo DuckDB; não PostgreSQL

**Status:** aceita · **Data:** 24/10/2026

## Contexto

Faltavam banco de dados, Power BI e *lakehouse*; o perfil da corretora é Databricks.

## Decisão

O L1: 10 tabelas Delta, 8 restrições de qualidade em SQL, a Tabela 2 refeita em SQL e Parquet para o Power BI. O DuckDB só lê (a extensão Delta não faz MERGE); a leitura é pelo pyarrow sobre os arquivos de cada versão. O PostgreSQL fica para o registro de consultas quando houver vários usuários (hoje SQLite); o L2 (Databricks Free Edition) fica para depois da entrega.

## Consequências

- + formato aberto, motor trocável, *time travel*;
- − mais uma cópia derivada dos dados (ao lado do `linhagem.json` e do Neo4j); as tabelas ficam fora do Git.

## Fontes

- `docs/19`, seções 2, 4, 7 e 8
- `docs/23`, seção 1
- `ferramentas/lakehouse/`
