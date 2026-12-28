from django.urls import path
from . import views

urlpatterns = [
    path("", views.project_list, name="project_list"),
    path("resolvit/", views.detail, name="resolvit"),
    path("finguard/", views.detail, name="finguard"),
    path("splitsmart/", views.detail, name="splitsmart"),
    path("sales-dashboard/", views.detail, name="sales_dashboard"),
    path("powerbi-dashboard/", views.detail, name="powerbi_dashboard"),
    path("customer-churn/", views.detail, name="customer_churn"),
    path("traffic-analytics/", views.detail, name="traffic_analytics"),
    path("smartstock-ai/", views.detail, name="smartstock_ai"),
]
