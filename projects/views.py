from django.shortcuts import render # type: ignore

def project_list(request):
    return render(request, "projects/project_list.html")


def sales_dashboard(request):
    return render(request, 'projects/sales_dashboard.html')

def powerbi_dashboard(request):
    return render(request, "projects/Powerbidashboard.html")

def customer_churn(request):
    return render(request, "projects/customer_churn.html")

def traffic_analytics(request):
    return render(request, "projects/traffic_analytics.html")

def smartstock_ai(request):
    return render(request, "projects/smartstock_ai.html")

def splitsmart(request):
    return render(request, "projects/splitsmart.html")
