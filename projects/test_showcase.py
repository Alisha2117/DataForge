from django.test import TestCase, override_settings
from django.urls import reverse
from django.contrib.staticfiles import finders
import re

@override_settings(STORAGES={"staticfiles":{"BACKEND":"django.contrib.staticfiles.storage.StaticFilesStorage"},
                            "default":{"BACKEND":"django.core.files.storage.FileSystemStorage"}})
class ShowcaseTest(TestCase):
    def test_projects(self):
        for name in ["project_list","smartstock_ai","sales_dashboard","powerbi_dashboard",
                     "customer_churn","traffic_analytics"]:
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200)
            links = re.findall(r'href="[^"]*static/(home/[^"]+)"', response.content.decode())
            self.assertTrue(links)
            for path in links:
                self.assertTrue(finders.find(path), path)

    def test_featured_apps(self):
        for page in ("home", "project_list"):
            response = self.client.get(reverse(page))
            for name, label, repo in [
                ("splitsmart", "SplitSmart", "SplitSmart"),
                ("smartstock_ai", "SmartStock AI", "SmartStock-AI"),
            ]:
                self.assertContains(response, label)
                self.assertContains(response, reverse(name))
                self.assertContains(response, f"https://github.com/Alisha2117/{repo}")
            self.assertContains(response, "home/reports/smartstock_ai.html")
        self.assertContains(self.client.get(reverse("splitsmart")), "Split equally")

    def test_new_portfolio_apps(self):
        for page in ("home", "project_list"):
            response = self.client.get(reverse(page))
            for name, label in [("resolvit", "ResolvIT"), ("finguard", "FinGuard")]:
                self.assertContains(response, label)
                self.assertContains(response, reverse(name))
                self.assertContains(response, f"https://github.com/Alisha2117/DataForge/tree/main/portfolio-apps/{label}")
                self.assertTrue(finders.find(f"home/reports/{name}.html"))
        for name in ("resolvit", "finguard"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, f"home/reports/{name}.html")
