from unittest.mock import patch
from django.core import mail
from django.test import TestCase, override_settings


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    EMAIL_HOST_USER="portfolio@example.com",
    STORAGES={"staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}},
)
class ContactTests(TestCase):
    data = {"name": "Visitor", "email": "visitor@example.com", "message": "Test message"}

    def test_contact(self):
        response = self.client.post("/", self.data, follow=True)
        self.assertContains(response, "your message was sent")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].reply_to, [self.data["email"]])
        self.assertNotContains(self.client.get("/"), "your message was sent")

    def test_invalid(self):
        response = self.client.post("/", {**self.data, "email": "bad"})
        self.assertContains(response, "Enter a valid email address")
        self.assertFalse(mail.outbox)

    @patch("home.views.EmailMessage.send", side_effect=TimeoutError)
    def test_delivery_failure(self, send):
        response = self.client.post("/", self.data)
        self.assertContains(response, "Delivery failed")
        self.assertContains(response, "Test message")
        self.assertContains(response, "mailto:")
