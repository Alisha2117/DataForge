from django.shortcuts import render
from django.core.mail import send_mail
from django.contrib import messages
from django.conf import settings


def home(request):

    if request.method == "POST":

        name = request.POST.get("name")
        email = request.POST.get("email")
        message = request.POST.get("message")

        full_message = f"""
Name: {name}

Email: {email}

Message:

{message}
"""

        try:
            send_mail(
                subject=f"Portfolio Contact Form - {name}",
                message=full_message,
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=["parweenbenazir@gmail.com"],
                fail_silently=False,
            )

            print("EMAIL SENT SUCCESSFULLY")

            messages.success(
                request,
                "Your message has been sent successfully!"
            )

        except Exception as e:
            print("EMAIL ERROR:", e)

    return render(request, "home/index.html")