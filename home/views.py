import logging
from smtplib import SMTPException

from django import forms
from django.conf import settings
from django.contrib import messages
from django.core.mail import BadHeaderError, EmailMessage
from django.shortcuts import redirect, render
from django.urls import reverse

from projects.catalog import PROJECTS

CONTACT = "parweenbenazir@gmail.com"


class ContactForm(forms.Form):
    name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={"autocomplete": "name"}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    message = forms.CharField(max_length=4000, widget=forms.Textarea(attrs={"rows": 5}))


def home(request):
    form = ContactForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        data = form.cleaned_data
        email = EmailMessage(
            "DataForge portfolio enquiry",
            f"From {data['name']} <{data['email']}>\n\n{data['message']}",
            settings.EMAIL_HOST_USER, [CONTACT], reply_to=[data["email"]],
        )
        try:
            sent = email.send()
        except (OSError, SMTPException, BadHeaderError):
            logging.getLogger(__name__).warning("Portfolio email delivery failed")
            sent = 0
        if sent:
            messages.success(request, "Thanks, your message was sent.")
            return redirect(reverse("home") + "#contacts")
        form.add_error(None, "Delivery failed. Please try again or email me directly.")
    return render(request, "home/index.html", {
        "form": form, "contact": CONTACT, "projects": PROJECTS,
        "skills": ["Python", "SQL", "Power BI", "Excel", "Django", "Flask", "Machine learning", "Data visualisation", "Git & GitHub"],
    })
