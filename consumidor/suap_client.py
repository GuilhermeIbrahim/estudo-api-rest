"""Cliente de estudo para a API v2 do SUAP (consumo de API externa).

Uso (exige credenciais reais; não executado durante a elaboração do estudo):

    SUAP_USER=... SUAP_PASS=... python -m consumidor.suap_client

Pontos de atenção estudados:
- timeout em toda requisição (nunca deixar a chamada pendurada);
- raise_for_status() para transformar 4xx/5xx em exceção;
- credenciais por variável de ambiente, nunca no código;
- o esquema do cabeçalho varia conforme a fonte consultada ("Bearer" no material
  didático do IFRN; "JWT" em cliente PHP antigo), por isso é configurável e deve ser
  confirmado na documentação oficial do SUAP.
"""
import os

import requests

BASE_URL = os.environ.get("SUAP_BASE_URL", "https://suap.ifrn.edu.br/api/")


class SuapClient:
    def __init__(self, base_url=BASE_URL, esquema="Bearer", timeout=10):
        self.base_url = base_url.rstrip("/") + "/"
        self.esquema = esquema
        self.timeout = timeout
        self.sessao = requests.Session()
        self._access = None

    def login(self, usuario, senha):
        """POST v2/autenticacao/token/ -> guarda o token de acesso."""
        resp = self.sessao.post(
            self.base_url + "v2/autenticacao/token/",
            json={"username": usuario, "password": senha},
            timeout=self.timeout,
        )
        resp.raise_for_status()
        dados = resp.json()
        # Fontes consultadas divergem: material do IFRN lê "access"; cliente PHP antigo lê "token".
        self._access = dados.get("access") or dados["token"]

    def get(self, caminho, **params):
        if not self._access:
            raise RuntimeError("Chame login() antes.")
        resp = self.sessao.get(
            self.base_url + caminho.lstrip("/"),
            params=params,
            headers={"Authorization": f"{self.esquema} {self._access}"},
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()

    def meus_dados(self):
        return self.get("v2/minhas-informacoes/meus-dados/")


if __name__ == "__main__":
    cliente = SuapClient()
    cliente.login(os.environ["SUAP_USER"], os.environ["SUAP_PASS"])
    dados = cliente.meus_dados()
    # Imprime apenas os nomes dos campos, para não expor dados pessoais.
    print(sorted(dados.keys()))
