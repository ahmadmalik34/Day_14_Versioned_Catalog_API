"""The human-facing single-page front end (kept separate from the API)."""
from django.shortcuts import render
from django.urls import path
from django.views.decorators.csrf import ensure_csrf_cookie


@ensure_csrf_cookie
def showroom(request):
    return render(request, 'catalog/index.html')


urlpatterns = [
    path('', showroom, name='showroom'),
]
