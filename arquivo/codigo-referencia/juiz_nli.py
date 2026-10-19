"""Juiz de implicação para o agrupamento: modelo NLI multilíngue rodando na CPU."""


class JuizNLI:
    def __init__(self, nome: str, revisao: str, threads: int = 4):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        torch.set_num_threads(threads)
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(nome, revision=revisao)
        self.modelo = AutoModelForSequenceClassification.from_pretrained(nome, revision=revisao).eval()
        rotulos = {v.lower(): k for k, v in self.modelo.config.id2label.items()}
        self.id_implicacao = rotulos["entailment"]
        self.cache: dict[tuple[str, str], bool] = {}

    def implica(self, premissa: str, hipotese: str) -> bool:
        chave = (premissa, hipotese)
        if chave not in self.cache:
            with self.torch.inference_mode():
                enc = self.tok(premissa, hipotese, truncation=True, max_length=512, return_tensors="pt")
                logits = self.modelo(**enc).logits[0]
            self.cache[chave] = int(logits.argmax()) == self.id_implicacao
        return self.cache[chave]

    def para_pergunta(self, pergunta: str):
        """Como em Kuhn et al. (2023): a pergunta entra junto, para dar contexto ao juiz."""
        return lambda a, b: self.implica(f"{pergunta} {a}", f"{pergunta} {b}")
