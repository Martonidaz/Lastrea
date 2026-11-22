"""A busca na internet da Lastrea (automático) (21/11/2026): o DuckDuckGo, pela biblioteca `ddgs` (sem chave e sem conta).

Só a Lastrea (automático) a usa, e só quando a pessoa responde "sim" à pergunta "Quer que eu procure na internet?" com a
internet ligada no painel (Operação › Serviços; desligada por padrão, e cada ligar e desligar vai para a auditoria).
As 6 variantes do TCC nunca a usam: o protocolo é sem internet. A pergunta sai do computador para o DuckDuckGo: é o
preço de buscar na web (LGPD: o e-mail de quem perguntou não vai junto).
"""


def buscar_duckduckgo(pergunta: str, n: int = 5) -> list[dict]:
    """[{titulo, link, trecho}] dos n primeiros resultados, em português do Brasil. Levanta erro se a biblioteca
    faltar ou a busca falhar: quem chama transforma em mensagem para o chat."""
    try:
        from ddgs import DDGS                                       # só aqui: sem a internet, nem é importada
    except ImportError as erro:
        raise RuntimeError("falta a biblioteca ddgs: pip install -r requirements.txt") from erro
    resultados = DDGS().text(pergunta, region="br-pt", max_results=n) or []
    return [{"titulo": r.get("title", ""), "link": r.get("href", ""), "trecho": r.get("body", "")} for r in resultados][:n]
