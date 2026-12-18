"""Cliente de estudo para a API REST deste projeto (token + leitura + exportação).

Uso, com o servidor rodando em http://localhost:8000:

    API_USER=admin API_PASS=... python -m consumidor.sadhi_client
"""
import os

import requests

BASE = os.environ.get("SADHI_API", "http://localhost:8000/api/v1/")


def obter_token(usuario, senha):
    r = requests.post(BASE + "auth/token/", json={"username": usuario, "password": senha}, timeout=10)
    r.raise_for_status()
    return r.json()["token"]


def exportar_horario(token, campus=None):
    params = {"campus": campus} if campus else {}
    r = requests.get(
        BASE + "aulas/exportacao/",
        params=params,
        headers={"Authorization": f"Token {token}"},
        timeout=10,
    )
    r.raise_for_status()
    return r.json()


if __name__ == "__main__":
    tk = obter_token(os.environ["API_USER"], os.environ["API_PASS"])
    horario = exportar_horario(tk)
    print(f"versão={horario['versao']} total={horario['total']}")
