from django.urls import path
from . import views

urlpatterns = [
    path("splitsmart/", views.splitsmart, name="splitsmart"),
    path("", views.project_list, name="project_list"),
    path("sales-dashboard/", views.sales_dashboard, name="sales_dashboard"),
    path("powerbi-dashboard/", views.powerbi_dashboard, name="powerbi_dashboard"),
    path(
    "customer-churn/",
    views.customer_churn,
    name="customer_churn",
),
    path(
    "traffic-analytics/",
    views.traffic_analytics,
    name="traffic_analytics",
),
    path(
    "smartstock-ai/",
    views.smartstock_ai,
    name="smartstock_ai",
),
]