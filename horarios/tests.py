from django.contrib.auth.models import User
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Disciplina, Docente


class ApiBase(APITestCase):
    def setUp(self):
        self.staff = User.objects.create_user("admin", password="senha-forte-123", is_staff=True)
        self.leitor = User.objects.create_user("leitor", password="senha-forte-123")
        self.token_staff = Token.objects.create(user=self.staff)
        self.token_leitor = Token.objects.create(user=self.leitor)
        self.docente = Docente.objects.create(matricula="111", nome="Docente A", campus="Exemplo")
        self.docente2 = Docente.objects.create(matricula="222", nome="Docente B", campus="Exemplo")
        self.disc = Disciplina.objects.create(codigo="MAT1", nome="Matemática I", carga_horaria=80)

    def como(self, token):
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token.key)

    def payload_aula(self, **extra):
        dados = {
            "disciplina": self.disc.id,
            "docente": self.docente.id,
            "turma": "1A",
            "dia_semana": 1,
            "hora_inicio": "08:00",
            "hora_fim": "08:45",
            "sala": "A1",
        }
        dados.update(extra)
        return dados


class AutenticacaoTests(ApiBase):
    def test_sem_token_retorna_401(self):
        resposta = self.client.get("/api/v1/docentes/")
        self.assertEqual(resposta.status_code, 401)

    def test_obtem_token_com_usuario_e_senha(self):
        resposta = self.client.post(
            "/api/v1/auth/token/", {"username": "leitor", "password": "senha-forte-123"}, format="json"
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["token"], self.token_leitor.key)

    def test_leitor_nao_cria_docente(self):
        self.como(self.token_leitor)
        resposta = self.client.post(
            "/api/v1/docentes/", {"matricula": "333", "nome": "X", "campus": "Exemplo"}, format="json"
        )
        self.assertEqual(resposta.status_code, 403)

    def test_staff_cria_docente(self):
        self.como(self.token_staff)
        resposta = self.client.post(
            "/api/v1/docentes/", {"matricula": "333", "nome": "X", "campus": "Exemplo"}, format="json"
        )
        self.assertEqual(resposta.status_code, 201)


class ConflitoTests(ApiBase):
    def test_docente_nao_pode_ter_duas_aulas_no_mesmo_horario(self):
        self.como(self.token_staff)
        self.assertEqual(self.client.post("/api/v1/aulas/", self.payload_aula(), format="json").status_code, 201)
        resposta = self.client.post("/api/v1/aulas/", self.payload_aula(turma="2A"), format="json")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("docente", resposta.data)

    def test_turma_nao_pode_ter_duas_aulas_no_mesmo_horario(self):
        self.como(self.token_staff)
        self.client.post("/api/v1/aulas/", self.payload_aula(), format="json")
        resposta = self.client.post("/api/v1/aulas/", self.payload_aula(docente=self.docente2.id), format="json")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("turma", resposta.data)

    def test_hora_fim_deve_ser_posterior(self):
        self.como(self.token_staff)
        resposta = self.client.post("/api/v1/aulas/", self.payload_aula(hora_fim="07:00"), format="json")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("hora_fim", resposta.data)


class ImportacaoExportacaoTests(ApiBase):
    def test_importacao_cria_e_depois_atualiza(self):
        self.como(self.token_staff)
        corpo = {
            "docentes": [
                {"matricula": "900", "nome": "Novo 1", "campus": "Exemplo"},
                {"matricula": "901", "nome": "Novo 2", "campus": "Exemplo"},
            ]
        }
        r1 = self.client.post("/api/v1/docentes/importacao/", corpo, format="json")
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.data, {"criados": 2, "atualizados": 0})

        corpo["docentes"][0]["nome"] = "Novo 1 (editado)"
        r2 = self.client.post("/api/v1/docentes/importacao/", corpo, format="json")
        self.assertEqual(r2.data, {"criados": 0, "atualizados": 2})
        self.assertEqual(Docente.objects.get(matricula="900").nome, "Novo 1 (editado)")

    def test_importacao_vazia_e_rejeitada(self):
        self.como(self.token_staff)
        resposta = self.client.post("/api/v1/docentes/importacao/", {"docentes": []}, format="json")
        self.assertEqual(resposta.status_code, 400)

    def test_exportacao_tem_formato_versionado(self):
        self.como(self.token_staff)
        self.client.post("/api/v1/aulas/", self.payload_aula(), format="json")
        self.como(self.token_leitor)
        resposta = self.client.get("/api/v1/aulas/exportacao/", {"campus": "Exemplo"})
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["versao"], "1.0")
        self.assertEqual(resposta.data["total"], 1)
        self.assertEqual(resposta.data["aulas"][0]["docente_nome"], "Docente A")
