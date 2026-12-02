from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class DeconnexionTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="admin-test",
            password="test-password-123",
            role="admin",
        )

    def test_post_deconnexion_ferme_la_session_et_redirige(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse("Deconnexion"))

        self.assertRedirects(response, reverse("connexion"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_get_ne_deconnecte_pas(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("Deconnexion"))

        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)
