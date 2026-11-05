from unittest import mock

from django.test import TestCase, override_settings
from twilio.request_validator import RequestValidator

TOKEN = "token_de_prueba"
URL = "/whatsapp/webhook/"


@override_settings(SECURE_SSL_REDIRECT=False)
@mock.patch("whatsapp_bot.views.TWILIO_AUTH_TOKEN", TOKEN)
class WebhookTwilioTests(TestCase):
    def _post(self, data, firmar=True):
        headers = {}
        if firmar:
            firma = RequestValidator(TOKEN).compute_signature("http://testserver" + URL, data)
            headers["HTTP_X_TWILIO_SIGNATURE"] = firma
        return self.client.post(URL, data, **headers)

    def test_twilio_firmado_recibe_respuesta_sin_login(self):
        r = self._post({"Body": "ayuda", "From": "whatsapp:+5490000000"})
        self.assertEqual(r.status_code, 200)  # antes: 302 al login
        self.assertIn(b"<Response>", r.content)

    def test_pedido_sin_firma_se_rechaza(self):
        r = self._post({"Body": "deuda", "From": "whatsapp:+1"}, firmar=False)
        self.assertEqual(r.status_code, 403)

    def test_firma_falsa_se_rechaza(self):
        r = self.client.post(URL, {"Body": "deuda"}, HTTP_X_TWILIO_SIGNATURE="falsa")
        self.assertEqual(r.status_code, 403)
