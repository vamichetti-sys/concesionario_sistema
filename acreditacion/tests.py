import io
import json
import socket
import urllib.error
from unittest import mock

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from clientes.models import Cliente

from . import bcra
from .models import ConsultaCrediticia, LineaCredito

CUIL_OK = "20123456786"  # dígito verificador válido


def _deudas(*situaciones, montos=None):
    montos = montos or [100] * len(situaciones)
    return {
        "identificacion": int(CUIL_OK), "denominacion": "PEREZ JUAN",
        "periodos": [{"periodo": "202611", "entidades": [
            {"entidad": f"BANCO {i}", "situacion": s, "monto": m, "diasAtrasoPago": 0}
            for i, (s, m) in enumerate(zip(situaciones, montos))
        ]}],
    }


def _cheques(*pagados):
    return {"denominacion": "PEREZ JUAN", "causales": [{"causal": "SIN FONDOS", "entidades": [{
        "entidad": 11, "detalle": [
            {"nroCheque": i, "fechaRechazo": "2026-01-10", "monto": 5000,
             "fechaPago": "2026-02-01" if p else None}
            for i, p in enumerate(pagados)
        ]}]}]}


class CuilTest(TestCase):
    def test_valido(self):
        self.assertEqual(bcra.validar_cuil("20-12345678-6"), CUIL_OK)

    def test_digito_incorrecto(self):
        with self.assertRaises(ValueError):
            bcra.validar_cuil("20-12345678-5")

    def test_largo(self):
        with self.assertRaises(ValueError):
            bcra.validar_cuil("2012345678")

    def test_enmascarado(self):
        self.assertEqual(bcra.enmascarar_cuil(CUIL_OK), "**-****5678-6")
        self.assertNotIn("1234", bcra.enmascarar_cuil(CUIL_OK))


class SemaforoTest(TestCase):
    def test_sin_deudas(self):
        self.assertEqual(bcra.calcular_semaforo({"deudas": None, "cheques": None}), ("verde", 0))

    def test_situacion_1(self):
        self.assertEqual(bcra.calcular_semaforo({"deudas": _deudas(1, 1), "cheques": None})[0], "verde")

    def test_situacion_2(self):
        self.assertEqual(bcra.calcular_semaforo({"deudas": _deudas(1, 2), "cheques": None}), ("amarillo", 2))

    def test_situacion_3(self):
        self.assertEqual(bcra.calcular_semaforo({"deudas": _deudas(1, 3), "cheques": None}), ("rojo", 3))

    def test_cheque_impago(self):
        self.assertEqual(bcra.calcular_semaforo({"deudas": _deudas(1), "cheques": _cheques(False)})[0], "rojo")

    def test_cheque_pagado_no_es_verde(self):
        self.assertEqual(bcra.calcular_semaforo({"deudas": _deudas(1), "cheques": _cheques(True)})[0], "amarillo")

    def test_monto_en_miles(self):
        _, filas = bcra.entidades_ultimo_periodo({"deudas": _deudas(1, montos=[250])})
        self.assertEqual(filas[0]["monto"], 250000)


class HttpTest(TestCase):
    def _http_error(self, code):
        return urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(b"{}"))

    def test_404_es_sin_datos(self):
        with mock.patch("urllib.request.urlopen", side_effect=self._http_error(404)):
            self.assertEqual(bcra.consultar(CUIL_OK), {"deudas": None, "cheques": None})

    def test_timeout(self):
        with mock.patch("urllib.request.urlopen", side_effect=socket.timeout()):
            with self.assertRaisesRegex(bcra.ErrorBCRA, "tardó demasiado"):
                bcra.consultar(CUIL_OK)

    def test_sin_conexion(self):
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("x")):
            with self.assertRaisesRegex(bcra.ErrorBCRA, "No se pudo conectar"):
                bcra.consultar(CUIL_OK)

    def test_error_500(self):
        with mock.patch("urllib.request.urlopen", side_effect=self._http_error(500)):
            with self.assertRaisesRegex(bcra.ErrorBCRA, "500"):
                bcra.consultar(CUIL_OK)


@override_settings(SECURE_SSL_REDIRECT=False)
class VistasTest(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("admin1", password="x", is_superuser=True, is_staff=True)
        self.client.force_login(self.admin)
        self.cliente = Cliente.objects.create(nombre_completo="Juan Perez", dni_cuit="12345678")

    def _consultar(self, **extra):
        datos = {"cuil": "20-12345678-6", "autorizada": "on", **extra}
        with mock.patch("acreditacion.bcra.consultar",
                        return_value={"deudas": _deudas(1, 2), "cheques": None}):
            return self.client.post(reverse("acreditacion:consulta"), datos)

    def test_lineas_iniciales_cargadas(self):
        self.assertEqual(
            set(LineaCredito.objects.values_list("entidad", flat=True)),
            {"Banco Provincia", "Banco Nación", "Lever"},
        )
        self.assertFalse(LineaCredito.objects.filter(cotizador_url="").exists())

    def test_exige_autorizacion(self):
        r = self._consultar(autorizada="")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(ConsultaCrediticia.objects.count(), 0)
        self.assertContains(r, "autorizado la consulta")

    def test_cuil_invalido(self):
        r = self._consultar(cuil="20-12345678-5")
        self.assertContains(r, "dígito verificador")
        self.assertEqual(ConsultaCrediticia.objects.count(), 0)

    def test_consulta_guarda_y_vincula_cliente(self):
        r = self._consultar()
        c = ConsultaCrediticia.objects.get()
        self.assertRedirects(r, reverse("acreditacion:detalle", args=[c.pk]))
        self.assertEqual(c.semaforo, "amarillo")
        self.assertEqual(c.cliente, self.cliente)  # match por DNI
        self.assertEqual(c.usuario, self.admin)

        r = self.client.get(reverse("acreditacion:detalle", args=[c.pk]))
        self.assertContains(r, "AMARILLO")
        self.assertContains(r, "BANCO 1")
        self.assertContains(r, "Créditos disponibles")

    def test_error_bcra_no_guarda(self):
        with mock.patch("acreditacion.bcra.consultar", side_effect=bcra.ErrorBCRA("El BCRA tardó demasiado")):
            r = self.client.post(reverse("acreditacion:consulta"),
                                 {"cuil": CUIL_OK, "autorizada": "on"}, follow=True)
        self.assertContains(r, "El BCRA tardó demasiado")
        self.assertEqual(ConsultaCrediticia.objects.count(), 0)

    def test_listados_enmascaran_cuil(self):
        self._consultar()
        for url in (reverse("acreditacion:consulta"), reverse("acreditacion:historial"),
                    reverse("clientes:detalle_cliente", args=[self.cliente.pk])):
            r = self.client.get(url)
            self.assertContains(r, "**-****5678-6")
            self.assertNotContains(r, "20-12345678-6")
            self.assertNotContains(r, CUIL_OK)

    def test_lineas_filtradas_por_tipo_y_anio(self):
        LineaCredito.objects.filter(entidad="Banco Nación").update(anio_minimo=2015)
        from .views import lineas_disponibles
        usados = set(lineas_disponibles("usado", 2012).values_list("entidad", flat=True))
        self.assertEqual(usados, {"Banco Provincia", "Lever"})
        self.assertFalse(lineas_disponibles("usado").filter(tipo="0km").exists())

    def test_usuario_sin_permiso_bloqueado(self):
        from permisos.models import PermisoUsuario
        u = User.objects.create_user("vendedor", password="x")
        PermisoUsuario.objects.update_or_create(usuario=u, defaults={"claves": ["clientes"]})
        self.client.force_login(u)
        r = self.client.get(reverse("acreditacion:consulta"))
        self.assertEqual(r.status_code, 302)
        r = self.client.get(reverse("clientes:detalle_cliente", args=[self.cliente.pk]))
        self.assertNotContains(r, "Consultas crediticias")


@override_settings(SECURE_SSL_REDIRECT=False)
class EliminarTest(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_user("adm", password="x", is_superuser=True, is_staff=True))
        self.cli = Cliente.objects.create(nombre_completo="Ana", dni_cuit="1")
        self.c = ConsultaCrediticia.objects.create(cuil=CUIL_OK, semaforo="verde", cliente=self.cli)

    def test_get_no_borra(self):
        self.client.get(reverse("acreditacion:eliminar", args=[self.c.pk]))
        self.assertTrue(ConsultaCrediticia.objects.exists())

    def test_borra_y_vuelve_a_la_ficha(self):
        ficha = reverse("clientes:detalle_cliente", args=[self.cli.pk])
        self.assertContains(self.client.get(ficha), reverse("acreditacion:eliminar", args=[self.c.pk]))
        r = self.client.post(reverse("acreditacion:eliminar", args=[self.c.pk]), {"next": ficha})
        self.assertRedirects(r, ficha)
        self.assertFalse(ConsultaCrediticia.objects.exists())
        self.assertTrue(Cliente.objects.filter(pk=self.cli.pk).exists())

    def test_desde_detalle_va_al_historial(self):
        det = reverse("acreditacion:detalle", args=[self.c.pk])
        r = self.client.post(reverse("acreditacion:eliminar", args=[self.c.pk]), {"next": det})
        self.assertRedirects(r, reverse("acreditacion:historial"))

    def test_next_externo_ignorado(self):
        r = self.client.post(reverse("acreditacion:eliminar", args=[self.c.pk]), {"next": "//malo.com"})
        self.assertRedirects(r, reverse("acreditacion:historial"))
